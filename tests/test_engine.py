import concurrent.futures
import tempfile
import threading
import unittest
from pathlib import Path

from app.blueprint import compile_blueprint
from app.engine import Engine, EngineError, JOB_LIMIT
from app.simulation import FakeAdapter, SimulationFailure
from test_blueprint import sample


class Clock:
    def __init__(self):
        self.now = 1000

    def __call__(self):
        return self.now


class BlockingAdapter(FakeAdapter):
    def __init__(self):
        self.started = threading.Event()
        self.release = threading.Event()
        self.calls = 0

    def execute(self, action, workspace):
        if action == "start":
            self.calls += 1
            self.started.set()
            if not self.release.wait(3):
                raise RuntimeError("test synchronization timeout")
        return super().execute(action, workspace)


class EngineTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "state.sqlite"
        self.clock = Clock()
        self.engine = Engine(self.path, clock=self.clock)
        self.revision = compile_blueprint(sample())
        self.wid = self.engine.create(self.revision, "create")["id"]

    def complete(self, action, key=None):
        job = self.engine.enqueue(self.wid, action, key or action)
        return self.engine.run(self.wid, job["id"])

    def test_full_lifecycle_and_restart_recovery(self):
        self.assertEqual(self.engine.get(self.wid)["state"], "validated")
        self.assertEqual(self.complete("plan")["status"], "succeeded")
        self.assertIsNone(self.engine.get(self.wid)["plan"]["live_cost"])
        self.assertFalse(self.engine.get(self.wid)["plan"]["live_authorized"])
        preview = self.engine.get(self.wid)["plan"]["offline_preflight"]
        self.assertEqual(preview["cost"]["verdict"], "deny_unknown_price")
        self.assertFalse(preview["live_authorized"])
        # New engine process over same database can resume *queued* jobs.
        pending = self.engine.enqueue(self.wid, "start", "start")
        self.engine = Engine(self.path, clock=self.clock)
        self.assertEqual(self.engine.run(self.wid, pending["id"])["status"], "succeeded")
        state = self.engine.get(self.wid)
        self.assertEqual(state["state"], "running")
        self.assertEqual(len(state["inventory"]), 2)
        self.assertTrue(all(c["passed"] and c["evidence"] == "simulation" for c in state["checks"]))
        self.assertEqual(self.complete("verify")["status"], "succeeded")
        self.assertEqual(self.complete("end")["status"], "succeeded")
        self.assertEqual(self.engine.get(self.wid)["state"], "ended")
        self.assertEqual(self.engine.get(self.wid)["inventory"], [])
        events = self.engine.events(self.wid)
        self.assertTrue(any(e["state"] == "verifying" for e in events))
        self.assertEqual([e["seq"] for e in events], sorted(e["seq"] for e in events))

    def test_creation_and_action_idempotency(self):
        self.assertEqual(self.engine.create(self.revision, "create")["id"], self.wid)
        d = sample()
        d["version"] += 1
        with self.assertRaisesRegex(EngineError, "idempotency_conflict"):
            self.engine.create(compile_blueprint(d), "create")
        j = self.engine.enqueue(self.wid, "plan", "key")
        self.assertEqual(j, self.engine.enqueue(self.wid, "plan", "key"))
        with self.assertRaisesRegex(EngineError, "idempotency_conflict"):
            self.engine.enqueue(self.wid, "start", "key")
        result = self.engine.run(self.wid, j["id"])
        self.assertEqual(result, self.engine.run(self.wid, j["id"]))
        self.assertEqual(result, self.engine.enqueue(self.wid, "plan", "key"))

    def test_invalid_transition_and_workspace_busy(self):
        with self.assertRaisesRegex(EngineError, "invalid_transition"):
            self.engine.enqueue(self.wid, "start", "start")
        self.engine.enqueue(self.wid, "plan", "a")
        with self.assertRaisesRegex(EngineError, "workspace_busy"):
            self.engine.enqueue(self.wid, "plan", "b")
        with self.assertRaisesRegex(EngineError, "invalid_idempotency_key"):
            self.engine.enqueue(self.wid, "plan", "bad space")

    def test_concurrent_duplicate_create_and_enqueue(self):
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            ids = list(pool.map(lambda _: self.engine.create(self.revision, "shared")["id"], range(16)))
            jobs = list(pool.map(lambda _: self.engine.enqueue(self.wid, "plan", "shared")["id"], range(16)))
        self.assertEqual(len(set(ids)), 1)
        self.assertEqual(len(set(jobs)), 1)

    def test_concurrent_claim_and_cancellation_defeat_stale_completion(self):
        self.complete("plan")
        adapter = BlockingAdapter()
        self.engine = Engine(self.path, adapter=adapter, clock=self.clock)
        j = self.engine.enqueue(self.wid, "start", "start")
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            future = pool.submit(self.engine.run, self.wid, j["id"])
            try:
                self.assertTrue(adapter.started.wait(2))
                self.assertEqual(self.engine.run(self.wid, j["id"])["status"], "running")
                self.assertEqual(self.engine.cancel(self.wid, j["id"])["status"], "cancelled")
                self.assertEqual(self.engine.get(self.wid)["state"], "cleanup_pending")
            finally:
                adapter.release.set()
            self.assertEqual(future.result(3)["status"], "cancelled")
        self.assertEqual(adapter.calls, 1)
        self.assertEqual(self.engine.get(self.wid)["state"], "cleanup_pending")
        self.assertEqual(self.complete("end")["status"], "succeeded")

    def test_queued_cancel_and_timeout(self):
        j = self.engine.enqueue(self.wid, "plan", "a")
        self.assertEqual(self.engine.cancel(self.wid, j["id"])["status"], "cancelled")
        j = self.engine.enqueue(self.wid, "plan", "b")
        self.clock.now += JOB_LIMIT
        self.assertEqual(self.engine.run(self.wid, j["id"])["status"], "timed_out")
        self.assertEqual(self.engine.get(self.wid)["state"], "validated")

    def test_interrupted_claim_is_reconciled_after_deadline_not_reapplied(self):
        self.complete("plan")
        j = self.engine.enqueue(self.wid, "start", "start")
        # Reproduce durable claim as if the worker process died after claiming.
        with self.engine.write() as c:
            c.execute("UPDATE job SET status='running',claim='lost-worker' WHERE id=?", (j["id"],))
            c.execute("UPDATE workspace SET state='provisioning' WHERE id=?", (self.wid,))
        restarted = Engine(self.path, clock=self.clock)
        self.assertEqual(restarted.job(self.wid, j["id"])["status"], "running")
        self.clock.now += JOB_LIMIT
        self.assertEqual(restarted.job(self.wid, j["id"])["status"], "timed_out")
        self.assertEqual(restarted.get(self.wid)["state"], "cleanup_pending")
        self.assertEqual(restarted.run(self.wid, j["id"])["status"], "timed_out")

    def test_simulated_partial_failure_and_cleanup(self):
        class Failing(FakeAdapter):
            def execute(self, action, workspace):
                if action == "start":
                    raise SimulationFailure(inventory=[{"node": "application", "status": "simulated"}])
                return super().execute(action, workspace)
        self.complete("plan")
        self.engine = Engine(self.path, adapter=Failing(), clock=self.clock)
        j = self.complete("start")
        self.assertEqual(j["status"], "failed")
        self.assertEqual(j["error"], "simulated_failure")
        self.assertEqual(self.engine.get(self.wid)["state"], "cleanup_pending")
        self.assertEqual(len(self.engine.get(self.wid)["inventory"]), 1)
        self.assertEqual(self.complete("end")["status"], "succeeded")
        self.assertEqual(self.engine.get(self.wid)["inventory"], [])

    def test_expiry_is_observed_not_automatic_cleanup(self):
        self.complete("plan")
        self.complete("start")
        self.clock.now += 60 * 60
        state = self.engine.get(self.wid)
        self.assertEqual(state["state"], "cleanup_pending")
        self.assertEqual(len(state["inventory"]), 2)
        self.assertEqual(self.complete("end")["status"], "succeeded")

    def test_check_mismatch_is_failed_not_running(self):
        d = sample()
        d["checks"][0]["expected"] = "denied"
        self.wid = self.engine.create(compile_blueprint(d), "mismatch")["id"]
        self.complete("plan")
        j = self.complete("start")
        self.assertEqual(j["error"], "check_mismatch")
        self.assertEqual(self.engine.get(self.wid)["state"], "cleanup_pending")

    def test_workspace_job_isolation(self):
        other = self.engine.create(self.revision, "other")["id"]
        j = self.engine.enqueue(self.wid, "plan", "a")
        with self.assertRaisesRegex(EngineError, "job_not_found"):
            self.engine.run(other, j["id"])
        self.assertEqual(self.engine.get(other)["state"], "validated")

    def test_failed_cleanup_retains_inventory_and_can_retry_with_new_key(self):
        class FailedEnd(FakeAdapter):
            def execute(self, action, workspace):
                if action == "end":
                    raise SimulationFailure()
                return super().execute(action, workspace)
        self.complete("plan")
        self.complete("start")
        self.engine = Engine(self.path, adapter=FailedEnd(), clock=self.clock)
        self.assertEqual(self.complete("end")["status"], "failed")
        state = self.engine.get(self.wid)
        self.assertEqual((state["state"], len(state["inventory"])), ("cleanup_pending", 2))
        self.engine = Engine(self.path, clock=self.clock)
        self.assertEqual(self.complete("end", "end-retry")["status"], "succeeded")

    def test_expired_workspace_keeps_queued_cleanup_eligible(self):
        self.complete("plan")
        self.complete("start")
        self.clock.now += 3600 - 1
        end = self.engine.enqueue(self.wid, "end", "end")
        self.clock.now += 1
        self.assertEqual(self.engine.run(self.wid, end["id"])["status"], "succeeded")
        self.assertEqual(self.engine.get(self.wid)["state"], "ended")

    def test_malformed_adapter_result_fails_safely(self):
        class Broken(FakeAdapter):
            def execute(self, action, workspace):
                return {"wrong": True}
        self.engine = Engine(self.path, adapter=Broken(), clock=self.clock)
        job = self.complete("plan")
        self.assertEqual((job["status"], job["error"]), ("failed", "adapter_failure"))
        self.assertEqual(self.engine.get(self.wid)["state"], "failed")
