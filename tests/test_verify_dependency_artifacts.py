"""Digest-only verifier tests use synthetic bytes, never third-party binaries."""

from contextlib import redirect_stderr, redirect_stdout
from dataclasses import replace
import hashlib
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import verify_dependency_artifacts as verifier


class MetadataTests(unittest.TestCase):
    def setUp(self):
        temp = self.enterContext(tempfile.TemporaryDirectory())
        self.path = Path(temp) / "metadata.json"
        self.data = json.loads(verifier.METADATA.read_text(encoding="utf-8"))

    def save(self):
        self.path.write_text(json.dumps(self.data), encoding="utf-8")

    def test_actual_snapshot_has_six_coordinates(self):
        artifacts = verifier.load_metadata()
        self.assertEqual(len(artifacts), 6)
        self.assertEqual({a.platform for a in artifacts}, set(verifier.PLATFORMS))

    def test_duplicate_coordinate_rejected(self):
        self.data["artifacts"].append(self.data["artifacts"][0])
        self.save()
        with self.assertRaises(verifier.EvidenceError):
            verifier.load_metadata(self.path)

    def test_missing_platform_artifact_rejected(self):
        self.data["artifacts"].pop()
        self.save()
        with self.assertRaises(verifier.EvidenceError):
            verifier.load_metadata(self.path)

    def test_unknown_version_rejected(self):
        self.data["artifacts"][0]["version"] = "1.17.3"
        self.save()
        with self.assertRaises(verifier.EvidenceError):
            verifier.load_metadata(self.path)

    def test_untrusted_origin_rejected(self):
        self.data["artifacts"][0]["checksums_url"] = "https://example.invalid/checksums"
        self.save()
        with self.assertRaises(verifier.EvidenceError):
            verifier.load_metadata(self.path)

    def test_path_traversal_filename_rejected(self):
        self.data["artifacts"][0]["filename"] = "../terraform.zip"
        self.save()
        with self.assertRaises(verifier.EvidenceError):
            verifier.load_metadata(self.path)

    def test_bad_digest_format_rejected(self):
        self.data["artifacts"][0]["sha256"] = "x" * 64
        self.save()
        with self.assertRaises(verifier.EvidenceError):
            verifier.load_metadata(self.path)

    def test_execution_or_signature_claim_cannot_be_added(self):
        self.data["status"] = "signature_verified"
        self.save()
        with self.assertRaises(verifier.EvidenceError):
            verifier.load_metadata(self.path)
        self.data["status"] = verifier.STATUS
        self.data["execution_approved"] = True
        self.save()
        with self.assertRaises(verifier.EvidenceError):
            verifier.load_metadata(self.path)

    def test_duplicate_json_field_rejected(self):
        self.path.write_bytes(b'{"schema_version":1,"schema_version":1}')
        with self.assertRaises(verifier.EvidenceError):
            verifier.load_metadata(self.path)

    def test_non_ascii_checksum_manifest_rejected(self):
        with self.assertRaises(verifier.EvidenceError):
            verifier.parse_checksums(b"\xff")

    def test_checksum_manifest_duplicate_rejected(self):
        line = f"{'a' * 64}  example.zip\n".encode()
        with self.assertRaises(verifier.EvidenceError):
            verifier.parse_checksums(line + line)

    def test_checksum_manifest_traversal_rejected(self):
        with self.assertRaises(verifier.EvidenceError):
            verifier.parse_checksums(f"{'a' * 64}  ../example.zip\n".encode())

    def test_checksum_manifest_ignores_no_malformed_lines(self):
        with self.assertRaises(verifier.EvidenceError):
            verifier.parse_checksums(f"{'a' * 64}  example.zip\ninvalid\n".encode())

    def test_checksum_manifest_control_separator_rejected(self):
        with self.assertRaises(verifier.EvidenceError):
            verifier.parse_checksums(f"{'a' * 64}  a.zip\v{'b' * 64}  b.zip\n".encode())

    def test_checksum_manifest_text_and_binary_modes(self):
        self.assertEqual(verifier.parse_checksums(
            f"{'A' * 64}  a.zip\n{'b' * 64} *b.zip\n".encode()
        ), {"a.zip": "a" * 64, "b.zip": "b" * 64})


class LocalArtifactTests(unittest.TestCase):
    def setUp(self):
        temp = self.enterContext(tempfile.TemporaryDirectory())
        self.directory = Path(temp)
        self.artifacts = tuple(replace(a, sha256=hashlib.sha256(
            f"synthetic:{a.filename}".encode()).hexdigest()
        ) for a in verifier.load_metadata())
        self.platform = "linux_amd64"
        self.selected = [a for a in self.artifacts if a.platform == self.platform]
        for a in self.selected:
            (self.directory / a.filename).write_bytes(f"synthetic:{a.filename}".encode())
            (self.directory / a.checksums_name).write_bytes(
                f"{a.sha256}  {a.filename}\n".encode()
            )

    def verify(self):
        return verifier.verify_platform(self.directory, self.artifacts, self.platform)

    def test_three_synthetic_digests_match(self):
        self.assertEqual(set(self.verify()), {a.filename for a in self.selected})

    def test_wrong_archive_bytes_rejected(self):
        (self.directory / self.selected[0].filename).write_bytes(b"not the reviewed bytes")
        with self.assertRaises(verifier.EvidenceError):
            self.verify()

    def test_manifest_digest_disagreement_rejected(self):
        a = self.selected[0]
        (self.directory / a.checksums_name).write_bytes(f"{'0' * 64}  {a.filename}\n".encode())
        with self.assertRaises(verifier.EvidenceError):
            self.verify()

    def test_missing_manifest_target_rejected(self):
        a = self.selected[0]
        (self.directory / a.checksums_name).write_bytes(f"{a.sha256}  other.zip\n".encode())
        with self.assertRaises(verifier.EvidenceError):
            self.verify()

    def test_extra_file_rejected(self):
        (self.directory / "unrelated.txt").write_bytes(b"synthetic")
        with self.assertRaises(verifier.EvidenceError):
            self.verify()

    def test_missing_archive_rejected(self):
        (self.directory / self.selected[0].filename).rename(self.directory / "moved")
        with self.assertRaises(verifier.EvidenceError):
            self.verify()

    def test_direct_invalid_filename_is_rejected(self):
        artifacts = tuple(replace(a, filename="../synthetic.zip")
                          if a == self.selected[0] else a for a in self.artifacts)
        with self.assertRaises(verifier.EvidenceError):
            verifier.verify_platform(self.directory, artifacts, self.platform)

    def test_windows_named_payloads_match_without_windows_execution(self):
        other = self.directory / "windows"
        other.mkdir()
        selected = [a for a in self.artifacts if a.platform == "windows_amd64"]
        for a in selected:
            (other / a.filename).write_bytes(f"synthetic:{a.filename}".encode())
            (other / a.checksums_name).write_bytes(f"{a.sha256}  {a.filename}\n".encode())
        self.assertEqual(set(verifier.verify_platform(other, self.artifacts, "windows_amd64")),
                         {a.filename for a in selected})

    def test_wrong_platform_rejected(self):
        with self.assertRaises(verifier.EvidenceError):
            verifier.verify_platform(self.directory, self.artifacts, "windows_amd64")

    def test_empty_archive_rejected(self):
        (self.directory / self.selected[0].filename).write_bytes(b"")
        with self.assertRaises(verifier.EvidenceError):
            self.verify()

    def test_oversized_archive_rejected(self):
        with patch.object(verifier, "MAX_ARCHIVE_BYTES", 1):
            with self.assertRaises(verifier.EvidenceError):
                self.verify()

    def test_oversized_manifest_rejected(self):
        with patch.object(verifier, "MAX_METADATA_BYTES", 1):
            with self.assertRaises(verifier.EvidenceError):
                self.verify()

    @unittest.skipUnless(os.name == "posix", "symlink creation requires POSIX")
    def test_linked_archive_rejected(self):
        a = self.selected[0]
        file = self.directory / a.filename
        target = self.directory / "moved"
        file.rename(target)
        file.symlink_to(target)
        with self.assertRaises(verifier.EvidenceError):
            verifier.archive_sha256(file)

    def test_cli_success_never_claims_execution_or_signature(self):
        stdout, stderr = io.StringIO(), io.StringIO()
        with (patch.object(verifier, "load_metadata", return_value=self.artifacts),
              redirect_stdout(stdout), redirect_stderr(stderr)):
            self.assertEqual(verifier.main(["--artifact-dir", str(self.directory),
                                            "--platform", self.platform]), 0)
        self.assertEqual(stderr.getvalue(), "")
        self.assertIn("3 local archive digests match unsigned metadata", stdout.getvalue())
        self.assertIn("SIGNATURE VERIFIED: no; EXECUTION APPROVED: no", stdout.getvalue())
        self.assertNotIn(str(self.directory), stdout.getvalue())

    def test_cli_failure_diagnostic_does_not_echo_path(self):
        stderr = io.StringIO()
        with redirect_stderr(stderr):
            self.assertEqual(verifier.main(["--artifact-dir", str(self.directory / "private"),
                                            "--platform", self.platform]), 1)
        self.assertNotIn(str(self.directory), stderr.getvalue())

    def test_cli_metadata_only_reports_no_archive(self):
        stdout = io.StringIO()
        with redirect_stdout(stdout):
            self.assertEqual(verifier.main(["--metadata-only"]), 0)
        self.assertIn("6 reviewed artifact coordinates; no archive checked", stdout.getvalue())
        self.assertIn("EXECUTION APPROVED: no", stdout.getvalue())

    def test_missing_mode_or_platform_fails_closed(self):
        for args in ([], ["--artifact-dir", str(self.directory)], ["--metadata-only", "--platform", self.platform]):
            with self.subTest(args=len(args)), redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as error:
                    verifier.main(args)
                self.assertEqual(error.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
