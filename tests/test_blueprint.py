import copy
import json
import unittest
from pathlib import Path

from app.blueprint import BlueprintError, MAX_BODY, compile_blueprint, strict_json

EXAMPLE = Path(__file__).resolve().parents[1] / "doc" / "example-blueprint.json"


def sample():
    return json.loads(EXAMPLE.read_text())


class BlueprintTests(unittest.TestCase):
    def test_immutable_and_order_independent(self):
        d = sample()
        revision = compile_blueprint(d)
        d["nodes"].reverse()
        d["checks"].reverse()
        self.assertEqual(revision, compile_blueprint(d))
        d["name"] = "changed"
        self.assertNotEqual(revision.fingerprint, compile_blueprint(d).fingerprint)
        decoded = revision.document()
        decoded["name"] = "mutated"
        self.assertEqual(revision.document()["name"], "private-service-demo")
        self.assertEqual(len(revision.fingerprint), 64)

    def test_reject_invalid_dimensions_and_arbitrary_execution(self):
        cases = [
            (lambda d: d.update(command="echo nope"), "invalid_fields"),
            (lambda d: d.update(schema_version=True), "unsupported_schema"),
            (lambda d: d.update(schema_version=2), "unsupported_schema"),
            (lambda d: d.update(version=0), "invalid_version"),
            (lambda d: d.update(name="../outside"), "invalid_name"),
            (lambda d: d["workspace"].update(region="us-east-1"), "unsupported_region"),
            (lambda d: d["workspace"].update(duration_minutes=121), "invalid_duration"),
            (lambda d: d["nodes"].append(copy.deepcopy(d["nodes"][0])), "duplicate_node"),
            (lambda d: d.update(nodes=[]), "invalid_node_count"),
            (lambda d: d["nodes"][0].update(kind="arbitrary-vm"), "unsupported_node_kind"),
            (lambda d: d["nodes"][0].update(script="run"), "invalid_fields"),
            (lambda d: d["connections"][0].update(to="internet"), "invalid_node_reference"),
            (lambda d: d["connections"][0].update(to="application"), "invalid_node_reference"),
            (lambda d: d["connections"][0].update(port=22), "invalid_port"),
            (lambda d: d["connections"][0].update(port=True), "invalid_port"),
            (lambda d: d["connections"][0].update(port=65536), "invalid_port"),
            (lambda d: d["connections"][0].update(protocol="udp"), "unsupported_protocol"),
            (lambda d: d["connections"].append(copy.deepcopy(d["connections"][0])), "duplicate_connection"),
            (lambda d: d["checks"][0].update(expected="maybe"), "invalid_expected_result"),
            (lambda d: d["checks"][0].update(type="shell"), "unsupported_check"),
            (lambda d: d["checks"].append(copy.deepcopy(d["checks"][0])), "duplicate_check"),
            (lambda d: d["checks"][0].update(target="1.2.3.4"), "invalid_fields"),
        ]
        for change, code in cases:
            with self.subTest(code=code):
                d = sample()
                change(d)
                with self.assertRaisesRegex(BlueprintError, code):
                    compile_blueprint(d)

    def test_strict_json(self):
        for raw, code in [
            (b'{"a":1,"a":2}', "duplicate_json_key"),
            (b'{"a":NaN}', "invalid_json"),
            (b'\xff', "invalid_json"),
            (b'{' + b' ' * MAX_BODY, "body_too_large"),
            (b'[' * 2000 + b']' * 2000, "invalid_json"),
        ]:
            with self.subTest(code=code), self.assertRaisesRegex(BlueprintError, code):
                strict_json(raw)

    def test_valid_minimal_topology(self):
        d = sample()
        d["nodes"] = d["nodes"][:1]
        d["connections"] = []
        d["checks"] = []
        self.assertEqual(len(compile_blueprint(d).document()["nodes"]), 1)

    def test_failed_expectation_is_not_invalid_schema(self):
        d = sample()
        d["checks"][0]["expected"] = "denied"
        self.assertEqual(compile_blueprint(d).document()["checks"][0]["expected"], "denied")
