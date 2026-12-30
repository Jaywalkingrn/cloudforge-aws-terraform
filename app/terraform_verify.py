"""Guarded Terraform mock-only verification runner. It fails closed by default.

No user-supplied commands, Terraform source, credentials, network targets or
arbitrary provider paths. Only a reviewed toolchain manifest can unlock
execution; an absent binary/lock/source remains a blocking check.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import socket
import sys
import subprocess
import tempfile
from pathlib import Path

from app.preflight import MODULE, MODULE_FILES

MANIFEST = MODULE.parent / "toolchain.json"
SHA = re.compile(r"[a-f0-9]{64}")
PROVIDER_ZIP = "terraform-provider-aws_6.75.0_linux_amd64.zip"
LOCK = ".terraform.lock.hcl"
COMMANDS = (
    ("fmt", "-check", "-recursive"),
    ("init", "-backend=false", "-input=false", "-lockfile=readonly", "-no-color"),
    ("validate", "-no-color"),
    ("test", "-filter=tests/offline.tftest.hcl", "-no-color"),
)


class VerificationBlocked(RuntimeError):
    pass


def sha256(path):
    if not path.is_file() or path.is_symlink():
        raise VerificationBlocked("required_verified_file_missing")
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verify_artifact(path, expected):
    if type(expected) is not str or not SHA.fullmatch(expected):
        raise VerificationBlocked("missing_reviewed_digest")
    if sha256(path) != expected:
        raise VerificationBlocked("artifact_digest_mismatch")


def _reviewed_manifest():
    value = json.loads(MANIFEST.read_text())
    if value.get("status") != "verified":
        raise VerificationBlocked("toolchain_not_verified")
    if value.get("terraform_version") != "1.17.2" or value.get("provider_version") != "6.75.0":
        raise VerificationBlocked("toolchain_version_mismatch")
    return value


def mock_verify(binary: Path, provider_zip: Path):
    """Linux amd64 candidate; caller paths are accepted only after fixed digest checks.

    This function is for an isolated, network-disabled verification environment.
    The checked-in manifest binds signed artifacts and lock; missing or altered inputs block execution.
    """
    m = _reviewed_manifest()
    if provider_zip.name != PROVIDER_ZIP:
        raise VerificationBlocked("provider_filename_mismatch")
    verify_artifact(binary, m.get("verified_terraform_binary_sha256"))
    verify_artifact(provider_zip, m.get("verified_provider_zip_sha256"))
    verify_artifact(MODULE / LOCK, m.get("verified_lockfile_sha256"))
    # Refuse execution before subprocess when any non-loopback interface is present.
    if sys.platform != "linux" or any(name != "lo" for _, name in socket.if_nameindex()):
        raise VerificationBlocked("network_isolation_required")
    with tempfile.TemporaryDirectory(prefix="spawnready-tf-") as temp:
        root = Path(temp)
        stage = root / "workspace"
        stage.mkdir(mode=0o700)
        for path in (*MODULE_FILES, LOCK):
            src = MODULE / path
            if not src.is_file() or src.is_symlink():
                raise VerificationBlocked("module_source_missing")
            dst = stage / path
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)
        mirror = root / "mirror"
        package_path = mirror / "registry.terraform.io" / "hashicorp" / "aws"
        package_path.mkdir(parents=True)
        shutil.copyfile(provider_zip, package_path / PROVIDER_ZIP)
        # Only copied verified binary executes; avoid invoking caller's path
        # after it has been checked. Recheck the private staged copies.
        executable = root / "terraform"
        shutil.copyfile(binary, executable)
        verify_artifact(executable, m["verified_terraform_binary_sha256"])
        verify_artifact(package_path / PROVIDER_ZIP, m["verified_provider_zip_sha256"])
        verify_artifact(stage / LOCK, m["verified_lockfile_sha256"])
        executable.chmod(0o700)
        # json.dumps quotes the filesystem mirror path safely in HCL.
        config = root / "terraform.rc"
        config.write_text("disable_checkpoint = true\nprovider_installation {\n"
                          "  filesystem_mirror {\n    path = " + json.dumps(str(mirror)) +
                          '\n    include = ["registry.terraform.io/hashicorp/aws"]\n  }\n}\n')
        env = {"HOME": str(root), "PATH": "", "TF_CLI_CONFIG_FILE": str(config),
               "TF_IN_AUTOMATION": "1", "TF_INPUT": "0", "AWS_EC2_METADATA_DISABLED": "true",
               "TF_DATA_DIR": str(root / "tf-data"), "CHECKPOINT_DISABLE": "1"}
        results = []
        for command in COMMANDS:
            try:
                outcome = subprocess.run([str(executable), *command], cwd=stage, env=env,
                                         stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                         timeout=120, check=False,
                                         shell=False)
                item = {"command": command[0], "exit_code": outcome.returncode}
                if command[0] == "test":
                    match = re.search(r"(\d+) passed, (\d+) failed", outcome.stdout)
                    if match:
                        item["test_counts"] = {"passed": int(match[1]), "failed": int(match[2])}
                if outcome.returncode:
                    item["diagnostic_titles"] = re.findall(r"(?m)^Error: ([^\r\n]{1,180})$", outcome.stderr)[:4]
                results.append(item)
                if outcome.returncode != 0:
                    break
            except (subprocess.TimeoutExpired, OSError):
                results.append({"command": command[0], "error": "verification_execution_failed"})
                break
        # Results are command-level evidence. State, plans and raw logs are not returned.
        return results
