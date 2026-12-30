import json
import tempfile
import unittest
from pathlib import Path

from app.api import create_app
from app.blueprint import BlueprintError, compile_blueprint
from app.revisions import compare_revisions, compare_workspaces, export_revision, fork_revision, import_revision
from test_api import request
from test_blueprint import sample


def share(doc=None):
    return export_revision(compile_blueprint(sample() if doc is None else doc))


class RevisionTests(unittest.TestCase):
    def test_round_trip_canonical_and_intent_only(self):
        envelope = share()
        envelope["blueprint"]["nodes"].reverse()
        self.assertEqual(share(), export_revision(import_revision(envelope)))
        self.assertEqual(set(envelope), {"schema_version", "fingerprint", "blueprint"})

    def test_reject_tampered_or_privileged_fields(self):
        for change, error in [
            (lambda x: x.update(schema_version=True), "unsupported_share_schema"),
            (lambda x: x.update(fingerprint="x"), "invalid_fingerprint"),
            (lambda x: x["blueprint"].update(version=2), "fingerprint_mismatch"),
            (lambda x: x.update(approval=True), "invalid_fields"),
            (lambda x: x.update(state={}), "invalid_fields"),
            (lambda x: x["blueprint"]["workspace"].update(credentials="sensitive"), "invalid_fields"),
        ]:
            with self.subTest(error=error):
                envelope = share()
                change(envelope)
                with self.assertRaisesRegex(BlueprintError, error):
                    import_revision(envelope)

    def test_fork_resets_version_changes_identity_and_retains_original(self):
        doc = sample()
        doc["version"] = 8
        original = compile_blueprint(doc)
        fork = fork_revision(original, "new-experiment")
        self.assertEqual((fork.document()["name"], fork.document()["version"]), ("new-experiment", 1))
        self.assertEqual(original.document()["version"], 8)
        self.assertNotEqual(original.fingerprint, fork.fingerprint)
        for name in ("bad name", original.document()["name"], 3):
            with self.assertRaises(BlueprintError):
                fork_revision(original, name)

    def test_compare_deterministic_diff_and_expected_changes(self):
        a, b = sample(), sample()
        b["version"] = 2
        b["workspace"]["duration_minutes"] += 5
        b["connections"] = []
        b["checks"][0]["expected"] = "denied"
        b["nodes"].append({"name": "third", "kind": "linux-test-node"})
        rev_a, rev_b = compile_blueprint(a), compile_blueprint(b)
        diff = compare_revisions(rev_a, rev_b)
        self.assertFalse(diff["identical"])
        self.assertEqual(diff["nodes"]["added"][0]["name"], "third")
        self.assertEqual(len(diff["connections"]["removed"]), 1)
        # Change may sort to a different check; assert from original canonical values.
        self.assertEqual(len(diff["checks"]["changed"]), 1)
        self.assertEqual(len(diff["configuration"]["changed"]), 2)
        self.assertEqual(diff["evidence"]["mode"], "intent_only")
        b["nodes"].reverse()
        self.assertEqual(diff, compare_revisions(rev_a, compile_blueprint(b)))
        self.assertTrue(compare_revisions(rev_a, rev_a)["identical"])

    def test_untrusted_non_simulated_observation_not_returned(self):
        doc = sample()
        first = {**doc["checks"][0], "observed": "reachable", "passed": True,
                 "evidence": "live", "secret": "never-return"}
        w = {"blueprint": doc, "state": "running", "checks": [first]}
        evidence = compare_workspaces(w, w)["evidence"]
        self.assertEqual(evidence["before"]["recorded"], 0)
        self.assertNotIn("never-return", json.dumps(evidence))


class SharingApiTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.app = create_app(Path(tmp.name) / "db.sqlite")
        self.headers = {"X-SpawnReady-Local": "1"}

    async def post(self, path, body=None, key=None):
        h = dict(self.headers)
        if key:
            h["Idempotency-Key"] = key
        status, data, _ = await request(self.app, "POST", path, body=body, headers=h)
        return status, data

    async def get(self, path):
        status, data, _ = await request(self.app, "GET", path)
        return status, data

    async def run_action(self, w, action):
        base = f'/v1/workspaces/{w["id"]}'
        s, job = await self.post(base + "/jobs", {"action": action}, action)
        self.assertEqual(s, 202)
        s, result = await self.post(base + f'/jobs/{job["id"]}/run')
        self.assertEqual(s, 200)
        return result

    async def test_import_fork_separate_state_and_idempotency(self):
        s, a = await self.post("/v1/revisions/import", share(), "a")
        self.assertEqual(s, 201)
        await self.run_action(a, "plan")
        await self.run_action(a, "start")
        s, exported = await self.get(f'/v1/workspaces/{a["id"]}/revision')
        self.assertEqual((s, exported), (200, share()))
        s, b = await self.post("/v1/revisions/import", exported, "b")
        self.assertEqual((s, b["state"], b["inventory"], b["checks"], b["plan"]), (201, "validated", [], [], None))
        self.assertNotEqual(a["id"], b["id"])
        s, same = await self.post("/v1/revisions/import", exported, "b")
        self.assertEqual((s, same), (201, b))
        s, fork = await self.post("/v1/revisions/fork", {"revision": exported, "name": "experiment"}, "fork")
        self.assertEqual((s, fork["blueprint"]["name"], fork["state"]), (201, "experiment", "validated"))
        self.assertNotEqual(fork["id"], a["id"])
        s, actual = await self.get(f'/v1/workspaces/{a["id"]}')
        self.assertEqual(actual["state"], "running")

    async def test_evidence_diff_reports_missing_records_not_failures(self):
        s, a = await self.post("/v1/revisions/import", share(), "a")
        doc = sample()
        doc["connections"] = []
        s, b = await self.post("/v1/revisions/import", share(doc), "b")
        await self.run_action(a, "plan")
        await self.run_action(a, "start")
        body = {"before": a["id"], "after": b["id"]}
        s, diff = await self.post("/v1/workspaces/compare", body)
        self.assertEqual(s, 200)
        self.assertEqual(diff["evidence"]["after"]["recorded"], 0)
        self.assertEqual(diff["evidence"]["outcomes"]["changed"], [])
        await self.run_action(b, "plan")
        failed = await self.run_action(b, "start")
        self.assertEqual(failed["status"], "failed")
        s, diff = await self.post("/v1/workspaces/compare", body)
        self.assertEqual(s, 200)
        self.assertEqual(diff["evidence"]["after"]["state"], "cleanup_pending")
        changed = diff["evidence"]["outcomes"]["changed"]
        self.assertEqual(len(changed), 1)
        self.assertEqual((changed[0]["before"]["passed"], changed[0]["after"]["passed"]), (True, False))
        self.assertFalse(diff["evidence"]["live_authorized"])

    async def test_guard_invalid_and_compare_intent(self):
        s, _, _ = await request(self.app, "POST", "/v1/revisions/import", body=share())
        self.assertEqual(s, 403)
        envelope = share()
        envelope["live_authorized"] = True
        s, result = await self.post("/v1/revisions/import", envelope, "a")
        self.assertEqual((s, result), (422, {"error": "invalid_fields"}))
        s, diff = await self.post("/v1/revisions/compare", {"before": share(), "after": share()})
        self.assertEqual((s, diff["identical"], diff["evidence"]["mode"]), (200, True, "intent_only"))
        s, result = await self.post("/v1/workspaces/compare", {"before": [], "after": "b"})
        self.assertEqual((s, result), (422, {"error": "invalid_workspace"}))
        s, result = await self.post("/v1/workspaces/compare", {"before": "missing", "after": "b"})
        self.assertEqual((s, result), (404, {"error": "workspace_not_found"}))
