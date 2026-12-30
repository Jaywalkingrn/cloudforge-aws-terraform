import copy
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app.blueprint import Revision, compile_blueprint
from app.preflight import (MODULE, MODULE_FILES, PreflightError, PriceFixture,
                           build_preview, module_digest)
from app.terraform_verify import (COMMANDS, VerificationBlocked, mock_verify, verify_artifact)
from test_blueprint import sample

WID = "3a6ceeca-bc21-4aa2-9f90-5c4f235c1b1f"


class PreflightTests(unittest.TestCase):
    def setUp(self):
        self.rev = compile_blueprint(sample())

    def test_bounded_inputs_and_unknown_price_denial(self):
        x = build_preview(WID, self.rev)
        self.assertEqual(x["module_inputs"]["nodes"], ["application", "service"])
        self.assertEqual(x["module_inputs"]["connections"],
                         [{"source": "application", "destination": "service", "port": 8080}])
        self.assertEqual(x["resource_intent"]["directed_rules"], 2)
        self.assertEqual(x["resource_intent"]["public_ips"], 0)
        self.assertEqual(x["cost"]["verdict"], "deny_unknown_price")
        self.assertIsNone(x["cost"]["live_estimated_usd"])
        self.assertFalse(x["live_authorized"])

    def test_cost_fixture_math_and_quota(self):
        x = build_preview(WID, self.rev, PriceFixture("0.01", "0.10"))
        self.assertEqual(x["cost"]["demo_estimated_usd"], "0.022192")
        self.assertEqual(x["cost"]["verdict"], "within_demo_limit")
        self.assertFalse(x["live_authorized"])
        expensive = build_preview(WID, self.rev, PriceFixture("10", "1"))
        self.assertEqual(expensive["cost"]["verdict"], "deny_demo_limit")
        self.assertFalse(expensive["live_authorized"])

    def test_invalid_prices_denied(self):
        for x in ["0", "-1", "NaN", "Infinity", "1e2", "1000000000000"]:
            with self.subTest(price=x), self.assertRaises(PreflightError):
                build_preview(WID, self.rev, PriceFixture(x, "0.10"))
        with self.assertRaisesRegex(PreflightError, "untrusted_price_source"):
            build_preview(WID, self.rev, PriceFixture("0.01", "0.10", "pretend-live"))

    def test_fingerprint_binds_workspace_revision_prices_and_module(self):
        a = build_preview(WID, self.rev)
        self.assertEqual(a, build_preview(WID, self.rev))
        priced = build_preview(WID, self.rev, PriceFixture("0.01", "0.10"))
        self.assertNotEqual(a["preview_fingerprint"], priced["preview_fingerprint"])
        d = sample()
        d["version"] = 2
        self.assertNotEqual(a["preview_fingerprint"],
                            build_preview(WID, compile_blueprint(d))["preview_fingerprint"])
        with tempfile.TemporaryDirectory() as temp:
            for name in MODULE_FILES:
                p = Path(temp) / name
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes((MODULE / name).read_bytes())
            self.assertEqual(module_digest(temp), a["module_fingerprint"])
            with (Path(temp) / "main.tf").open("a") as f:
                f.write("\n# changed module\n")
            altered = build_preview(WID, self.rev, module_root=temp)
            self.assertNotEqual(altered["preview_fingerprint"], a["preview_fingerprint"])

    def test_reject_forged_revision_and_invalid_id(self):
        with self.assertRaisesRegex(PreflightError, "revision_integrity_mismatch"):
            build_preview(WID, Revision("0" * 64, self.rev.canonical))
        with self.assertRaisesRegex(PreflightError, "invalid_workspace_id"):
            build_preview("../escape", self.rev)

    def test_module_source_contract_static_not_terraform_validation(self):
        main = (MODULE / "main.tf").read_text()
        self.assertIn('associate_public_ip_address = false', main)
        self.assertIn('map_public_ip_on_launch = false', main)
        self.assertEqual(main.count("referenced_security_group_id"), 2)
        self.assertIn('http_tokens                 = "required"', main)
        self.assertIn('encrypted             = true', main)
        for prohibited in ('aws_internet_gateway', 'aws_nat_gateway', 'aws_eip',
                           'cidr_ipv4', 'cidr_ipv6', 'user_data', 'iam_instance_profile'):
            # Exclude comments: only configuration is being inspected.
            code = "\n".join(line for line in main.splitlines() if not line.lstrip().startswith("#"))
            self.assertNotIn(prohibited, code)
        self.assertIn('ami-00000000000000000', (MODULE / "variables.tf").read_text())
        self.assertIn('mock_provider "aws"', (MODULE / "tests/offline.tftest.hcl").read_text())
        self.assertEqual([(x[0]) for x in COMMANDS], ["fmt", "init", "validate", "test"])

    @patch("app.terraform_verify.subprocess.run")
    def test_runner_blocks_without_reviewed_toolchain(self, execute):
        with tempfile.TemporaryDirectory() as temp:
            manifest=Path(temp)/"toolchain.json"
            manifest.write_text('{"status":"unverified"}')
            with patch("app.terraform_verify.MANIFEST", manifest), self.assertRaisesRegex(VerificationBlocked, "toolchain_not_verified"):
                mock_verify(Path("/does/not/exist"), Path("/does/not/exist"))
        execute.assert_not_called()

    @patch("app.terraform_verify.subprocess.run")
    @patch("app.terraform_verify.socket.if_nameindex", return_value=[(1, "lo"), (2, "eth0")])
    @patch("app.terraform_verify.verify_artifact")
    @patch("app.terraform_verify._reviewed_manifest", return_value={})
    def test_runner_requires_isolated_network(self, manifest, artifacts, interfaces, execute):
        with self.assertRaisesRegex(VerificationBlocked, "network_isolation_required"):
            mock_verify(Path("/does/not/exist"), Path("/tmp/terraform-provider-aws_6.75.0_linux_amd64.zip"))
        execute.assert_not_called()

    def test_artifact_digest_mismatch_fail_closed(self):
        with tempfile.TemporaryDirectory() as temp:
            f = Path(temp) / "artifact"
            f.write_bytes(b"unverified")
            with self.assertRaisesRegex(VerificationBlocked, "artifact_digest_mismatch"):
                verify_artifact(f, "0" * 64)
            with self.assertRaisesRegex(VerificationBlocked, "missing_reviewed_digest"):
                verify_artifact(f, None)
