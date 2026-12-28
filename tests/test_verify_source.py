"""Adversarial checks of the narrow source-only M1-B guard."""

from contextlib import redirect_stderr, redirect_stdout
import io
import os
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

from scripts.verify_source import ContractError, MAX_SOURCE_BYTES, ROOT, main, verify


class SourceContractTests(unittest.TestCase):
    def setUp(self):
        temp = self.enterContext(tempfile.TemporaryDirectory())
        self.root = Path(temp)
        shutil.copytree(ROOT / "infra", self.root / "infra")
        shutil.copytree(ROOT / "tests/fixtures", self.root / "tests/fixtures")
        for name in (".python-version", ".terraform-version"):
            shutil.copyfile(ROOT / name, self.root / name)

    def replace(self, relative, old, new):
        path = self.root / relative
        source = path.read_text(encoding="utf-8")
        self.assertIn(old, source)
        path.write_bytes(source.replace(old, new, 1).encode("utf-8"))

    def append(self, relative, extra):
        with (self.root / relative).open("ab") as file:
            file.write(extra.encode("utf-8"))

    def test_reviewed_source_and_fixture_pass(self):
        self.assertEqual(len(verify(self.root)), 10)

    def test_whitespace_only_change(self):
        self.replace("infra/main.tf", "  name_prefix", "    name_prefix")
        self.assertEqual(len(verify(self.root)), 10)

    def test_unexpected_tf_file(self):
        (self.root / "infra/extra.tf").write_text("locals {}", encoding="utf-8")
        with self.assertRaises(ContractError):
            verify(self.root)

    def test_tf_json_override_is_rejected(self):
        (self.root / "infra/override.tf.json").write_text("{}", encoding="utf-8")
        with self.assertRaises(ContractError):
            verify(self.root)

    def test_nested_module_is_rejected(self):
        (self.root / "infra/nested").mkdir()
        with self.assertRaises(ContractError):
            verify(self.root)

    def test_managed_resource_is_rejected(self):
        self.append("infra/main.tf", '\nresource "aws_s3_bucket" "unexpected" {}\n')
        with self.assertRaises(ContractError):
            verify(self.root)

    def test_data_source_is_rejected(self):
        self.append("infra/main.tf", '\ndata "aws_caller_identity" "unexpected" {}\n')
        with self.assertRaises(ContractError):
            verify(self.root)

    def test_backend_is_rejected(self):
        self.append("infra/versions.tf", '\nterraform { backend "s3" {} }\n')
        with self.assertRaises(ContractError):
            verify(self.root)

    def test_module_is_rejected(self):
        self.append("infra/main.tf", '\nmodule "unexpected" { source = "./other" }\n')
        with self.assertRaises(ContractError):
            verify(self.root)

    def test_dynamic_local_expression_is_rejected(self):
        self.replace("infra/main.tf", 'format("%s-%s", var.project_name, var.environment)',
                     'file("synthetic-path")')
        with self.assertRaises(ContractError):
            verify(self.root)

    def test_provider_source_and_version_change_are_rejected(self):
        for old, new in (("hashicorp/aws", "example/aws"), ("= 6.74.0", ">= 6.74.0")):
            with self.subTest(new=new):
                path = self.root / "infra/versions.tf"
                original = path.read_bytes()
                self.replace("infra/versions.tf", old, new)
                with self.assertRaises(ContractError):
                    verify(self.root)
                path.write_bytes(original)

    def test_environment_default_and_allowlist_changes_are_rejected(self):
        self.replace("infra/variables.tf", '["dev", "test"]', '["dev", "prod"]')
        with self.assertRaises(ContractError):
            verify(self.root)

    def test_fixture_insecure_control_must_remain(self):
        self.replace("tests/fixtures/insecure-s3/main.tf",
                     "block_public_acls       = false", "block_public_acls       = true")
        with self.assertRaises(ContractError):
            verify(self.root)

    def test_fixture_nonexecution_version_guard_must_remain(self):
        self.replace("tests/fixtures/insecure-s3/main.tf", "< 0.0.0", "= 1.17.2")
        with self.assertRaises(ContractError):
            verify(self.root)

    def test_fixture_scan_suppression_is_rejected(self):
        self.append("tests/fixtures/insecure-s3/main.tf", "\n#trivy:ignore:AVD-AWS-0086\n")
        with self.assertRaises(ContractError):
            verify(self.root)

    def test_extra_fixture_file_is_rejected(self):
        (self.root / "tests/fixtures/insecure-s3/extra.tf").write_text("locals {}", encoding="utf-8")
        with self.assertRaises(ContractError):
            verify(self.root)

    def test_version_file_must_match(self):
        (self.root / ".terraform-version").write_bytes(b"1.17.3\n")
        with self.assertRaises(ContractError):
            verify(self.root)

    def test_missing_expected_file(self):
        (self.root / "infra/outputs.tf").rename(self.root / "outputs-backup.tf")
        with self.assertRaises(ContractError):
            verify(self.root)

    def test_invalid_utf8_rejected(self):
        (self.root / "infra/main.tf").write_bytes(b"\xff")
        with self.assertRaises(ContractError):
            verify(self.root)

    def test_oversized_source_rejected(self):
        (self.root / "infra/main.tf").write_bytes(b" " * (MAX_SOURCE_BYTES + 1))
        with self.assertRaises(ContractError):
            verify(self.root)

    def test_cli_exit_and_sanitized_diagnostic(self):
        stdout, stderr = io.StringIO(), io.StringIO()
        with patch("scripts.verify_source.ROOT", self.root), redirect_stdout(stdout), redirect_stderr(stderr):
            self.assertEqual(main(), 0)
        self.assertIn("10 source-contract checks passed", stdout.getvalue())
        self.assertEqual(stderr.getvalue(), "")
        self.append("infra/main.tf", '\nlocals { unexpected = "synthetic-sensitive-content" }\n')
        stdout, stderr = io.StringIO(), io.StringIO()
        with patch("scripts.verify_source.ROOT", self.root), redirect_stdout(stdout), redirect_stderr(stderr):
            self.assertEqual(main(), 1)
        self.assertIn("source contract mismatch", stderr.getvalue())
        self.assertNotIn("synthetic-sensitive-content", stderr.getvalue())
        self.assertNotIn(str(self.root), stderr.getvalue())
        self.assertEqual(stdout.getvalue(), "")

    def test_crlf_rejected(self):
        path = self.root / "infra/main.tf"
        path.write_bytes(path.read_bytes().replace(b"\n", b"\r\n"))
        with self.assertRaises(ContractError):
            verify(self.root)

    @unittest.skipUnless(os.name == "posix", "symlink test requires POSIX")
    def test_linked_source_directory_rejected(self):
        linked = self.root / "linked"
        shutil.copytree(self.root / "infra", linked)
        # Move our disposable test directory aside, not the repository.
        (self.root / "infra").rename(self.root / "original")
        (self.root / "infra").symlink_to(linked, target_is_directory=True)
        with self.assertRaises(ContractError):
            verify(self.root)


if __name__ == "__main__":
    unittest.main()
