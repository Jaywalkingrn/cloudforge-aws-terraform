"""Read-only digest evidence; NEVER an execution or signature-verification gate."""

import argparse
from contextlib import contextmanager
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys


ROOT = Path(__file__).resolve().parents[1]
METADATA = ROOT / "doc/dependency-artifacts.json"
VERSIONS = {
    "terraform": "1.17.2",
    "terraform-provider-aws": "6.74.0",
    "terraform-provider-archive": "2.8.1",
}
PLATFORMS = ("linux_amd64", "windows_amd64")
STATUS = "observed_unsigned_metadata_only"
MAX_METADATA_BYTES = 64 * 1024
MAX_ARCHIVE_BYTES = 1024 * 1024 * 1024
CHUNK_BYTES = 1024 * 1024
SHA256 = re.compile(r"[0-9a-f]{64}")
CHECKSUM_LINE = re.compile(r"([0-9A-Fa-f]{64}) [ *]([A-Za-z0-9][A-Za-z0-9_.-]*)")


class EvidenceError(Exception):
    """Fixed diagnostics only; no input contents or private paths."""


@dataclass(frozen=True)
class Artifact:
    component: str
    version: str
    platform: str
    filename: str
    checksums_url: str
    sha256: str

    @property
    def checksums_name(self) -> str:
        return f"{self.component}_{self.version}_SHA256SUMS"


def linked(path: Path) -> bool:
    return path.is_symlink() or (
        hasattr(path, "is_junction") and path.is_junction()
    )


def file_fingerprint(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_size, info.st_mtime_ns)


@contextmanager
def bounded_file(path: Path, limit: int):
    """Read one regular file; reject links, special files and detected changes."""
    if linked(path):
        raise EvidenceError("linked input rejected")
    before = path.lstat()
    if not stat.S_ISREG(before.st_mode) or not 0 < before.st_size <= limit:
        raise EvidenceError("nonregular, empty or oversized input")
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0)
    flags |= getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    descriptor = os.open(path, flags)
    try:
        opened = os.fstat(descriptor)
        if file_fingerprint(before) != file_fingerprint(opened):
            raise EvidenceError("input changed before read")
        with os.fdopen(descriptor, "rb", closefd=False) as stream:
            yield stream, opened.st_size
            if file_fingerprint(os.fstat(descriptor)) != file_fingerprint(opened):
                raise EvidenceError("input changed during read")
    finally:
        os.close(descriptor)


def read_small(path: Path) -> bytes:
    with bounded_file(path, MAX_METADATA_BYTES) as (stream, size):
        data = stream.read(MAX_METADATA_BYTES + 1)
        if len(data) != size or len(data) > MAX_METADATA_BYTES:
            raise EvidenceError("metadata changed or exceeds size limit")
    return data


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise EvidenceError("duplicate JSON field")
        result[key] = value
    return result


def validate_coordinate(artifact: Artifact) -> None:
    if (artifact.component not in VERSIONS or artifact.platform not in PLATFORMS):
        raise EvidenceError("unexpected artifact coordinate")
    version = VERSIONS[artifact.component]
    prefix = f"{artifact.component}_{version}"
    url = f"https://releases.hashicorp.com/{artifact.component}/{version}/{prefix}_SHA256SUMS"
    if (artifact.version != version
            or artifact.filename != f"{prefix}_{artifact.platform}.zip"
            or artifact.checksums_url != url
            or not SHA256.fullmatch(artifact.sha256)):
        raise EvidenceError("artifact version, filename, origin or digest format mismatch")


def load_metadata(path: Path = METADATA) -> tuple[Artifact, ...]:
    try:
        value = json.loads(read_small(path).decode("utf-8"),
                           object_pairs_hook=unique_object)
    except (UnicodeError, ValueError, RecursionError):
        raise EvidenceError("invalid metadata JSON") from None
    if (not isinstance(value, dict)
            or set(value) != {"schema_version", "observed_on", "status", "artifacts"}
            or type(value["schema_version"]) is not int
            or value["schema_version"] != 1
            or value["observed_on"] != "2026-12-27"
            or value["status"] != STATUS
            or not isinstance(value["artifacts"], list)):
        raise EvidenceError("metadata schema or unsigned status mismatch")

    expected = {(component, platform) for component in VERSIONS for platform in PLATFORMS}
    seen = set()
    result = []
    fields = {"component", "version", "platform", "filename", "checksums_url", "sha256"}
    for item in value["artifacts"]:
        if not isinstance(item, dict) or set(item) != fields or not all(
            isinstance(v, str) for v in item.values()
        ):
            raise EvidenceError("invalid artifact record")
        artifact = Artifact(**item)
        key = (artifact.component, artifact.platform)
        if key not in expected or key in seen:
            raise EvidenceError("unexpected or duplicate artifact coordinate")
        validate_coordinate(artifact)
        seen.add(key)
        result.append(artifact)
    if seen != expected:
        raise EvidenceError("incomplete artifact metadata")
    return tuple(result)


def parse_checksums(data: bytes) -> dict[str, str]:
    try:
        text = data.decode("ascii")
        lines = text.replace("\r\n", "\n").split("\n")
        if lines and lines[-1] == "":
            lines.pop()
    except UnicodeError:
        raise EvidenceError("non-ASCII checksum manifest") from None
    if not lines:
        raise EvidenceError("empty checksum manifest")
    result = {}
    for line in lines:
        match = CHECKSUM_LINE.fullmatch(line)
        if not match:
            raise EvidenceError("malformed checksum manifest")
        digest, name = match.groups()
        if name in result:
            raise EvidenceError("duplicate checksum filename")
        result[name] = digest.lower()
    return result


def archive_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    total = 0
    with bounded_file(path, MAX_ARCHIVE_BYTES) as (stream, size):
        while chunk := stream.read(CHUNK_BYTES):
            total += len(chunk)
            if total > size or total > MAX_ARCHIVE_BYTES:
                raise EvidenceError("archive changed or exceeds size limit")
            digest.update(chunk)
    if total != size:
        raise EvidenceError("archive changed during read")
    return digest.hexdigest()


def verify_platform(
    directory: Path, artifacts: tuple[Artifact, ...], platform: str
) -> list[str]:
    """Check a dedicated, stable local staging directory. Read files only."""
    selected = [artifact for artifact in artifacts if artifact.platform == platform]
    if platform not in PLATFORMS or {a.component for a in selected} != set(VERSIONS) or len(selected) != 3:
        raise EvidenceError("invalid or incomplete platform selection")
    for artifact in selected:
        validate_coordinate(artifact)
    if linked(directory) or not directory.is_dir():
        raise EvidenceError("expected unlinked artifact directory")
    expected = {name for a in selected for name in (a.filename, a.checksums_name)}
    if {entry.name for entry in directory.iterdir()} != expected:
        raise EvidenceError("artifact directory contains missing or unexpected entries")
    passed = []
    for artifact in selected:
        manifest = parse_checksums(read_small(directory / artifact.checksums_name))
        if manifest.get(artifact.filename) != artifact.sha256:
            raise EvidenceError("published digest snapshot and local manifest differ")
        if archive_sha256(directory / artifact.filename) != artifact.sha256:
            raise EvidenceError("archive digest mismatch")
        passed.append(artifact.filename)
    return passed


class SafeParser(argparse.ArgumentParser):
    def error(self, message):
        # argparse otherwise echoes user-controlled argument values.
        self.exit(2, "FAIL: invalid arguments; see --help\n")


def main(argv=None) -> int:
    parser = SafeParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--metadata-only", action="store_true",
                       help="check the unsigned repository snapshot; read no archive")
    modes.add_argument("--artifact-dir", type=Path,
                       help="explicit dedicated directory with three ZIPs and three checksum files")
    parser.add_argument("--platform", choices=PLATFORMS)
    args = parser.parse_args(argv)
    if (args.artifact_dir is None) != (args.platform is None):
        parser.error("platform required only with artifact directory")
    try:
        artifacts = load_metadata()
        if args.metadata_only:
            print(f"METADATA ONLY: {len(artifacts)} reviewed artifact coordinates; no archive checked.")
        else:
            passed = verify_platform(args.artifact_dir, artifacts, args.platform)
            for name in passed:
                print(f"DIGEST MATCH ONLY: {name}")
            print(f"{len(passed)} local archive digests match unsigned metadata.")
        print("SIGNATURE VERIFIED: no; EXECUTION APPROVED: no; PROVIDER LOCK: not generated.")
        return 0
    except (EvidenceError, OSError) as error:
        print(f"FAIL: {error}" if isinstance(error, EvidenceError)
              else "FAIL: input unavailable or unreadable", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
