"""SQLite-backed offline lifecycle. Explicit queue, claim, finish, and recovery."""
from __future__ import annotations

import json
import re
import sqlite3
import time
import uuid
from contextlib import contextmanager
from pathlib import Path

from app.blueprint import Revision
from app.revisions import compare_workspaces
from app.simulation import FakeAdapter, SimulationFailure

KEY = re.compile(r"[A-Za-z0-9_-]{1,128}")
ACTION_STATES = {
    "plan": {"validated"},
    "start": {"planned"},
    "verify": {"running"},
    "end": {"validated", "planned", "running", "failed", "cleanup_pending"},
}
ACTIVE = {"plan": "planning", "start": "provisioning", "verify": "verifying", "end": "ending"}
TERMINAL = {"plan": "planned", "start": "running", "verify": "running", "end": "ended"}
JOB_LIMIT = 120
SCHEMA_VERSION = 1


class EngineError(Exception):
    def __init__(self, code, status=409):
        super().__init__(code)
        self.code, self.status = code, status


def encoded(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"))


def key_ok(key):
    if type(key) is not str or not KEY.fullmatch(key):
        raise EngineError("invalid_idempotency_key", 400)


class Engine:
    def __init__(self, db, *, adapter=None, clock=time.time):
        self.db = Path(db)
        self.adapter = adapter if adapter is not None else FakeAdapter()
        self.clock = clock
        if str(db) == ":memory:":
            raise ValueError("Use a separate durable SQLite file")
        self.db.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        if self.db.is_symlink():
            raise ValueError("SQLite file cannot be a symlink")
        if not self.db.exists():
            try:
                self.db.touch(mode=0o600, exist_ok=False)
            except FileExistsError:
                pass
        with self.write() as c:
            v = c.execute("PRAGMA user_version").fetchone()[0]
            if v not in (0, SCHEMA_VERSION):
                raise ValueError("Unknown SQLite schema version")
            if v == 0:
                for sql in (
                    """CREATE TABLE IF NOT EXISTS workspace (
                    id TEXT PRIMARY KEY, create_key TEXT UNIQUE NOT NULL,
                    fingerprint TEXT NOT NULL, blueprint TEXT NOT NULL,
                    state TEXT NOT NULL, inventory TEXT NOT NULL DEFAULT '[]',
                    checks TEXT NOT NULL DEFAULT '[]', plan TEXT,
                    expires REAL, created REAL NOT NULL)""",
                    """CREATE TABLE IF NOT EXISTS job (
                    id TEXT PRIMARY KEY, workspace_id TEXT NOT NULL REFERENCES workspace(id),
                    idem TEXT NOT NULL, action TEXT NOT NULL, status TEXT NOT NULL,
                    original_state TEXT NOT NULL, deadline REAL NOT NULL,
                    claim TEXT, error TEXT, UNIQUE(workspace_id, idem))""",
                    """CREATE UNIQUE INDEX IF NOT EXISTS one_active_job
                    ON job(workspace_id) WHERE status IN ('queued','running')""",
                    """CREATE TABLE IF NOT EXISTS event (
                    seq INTEGER PRIMARY KEY, workspace_id TEXT NOT NULL REFERENCES workspace(id),
                    job_id TEXT, event TEXT NOT NULL, state TEXT NOT NULL, at REAL NOT NULL)""",
                ):
                    c.execute(sql)
                c.execute("PRAGMA user_version=1")

    @contextmanager
    def write(self):
        c = sqlite3.connect(self.db, timeout=5, isolation_level=None)
        c.row_factory = sqlite3.Row
        try:
            c.execute("PRAGMA foreign_keys=ON")
            c.execute("BEGIN IMMEDIATE")
            yield c
            c.commit()
        except BaseException:
            c.rollback()
            raise
        finally:
            c.close()

    def _event(self, c, wid, jid, event, state):
        c.execute("INSERT INTO event(workspace_id,job_id,event,state,at) VALUES(?,?,?,?,?)",
                  (wid, jid, event, state, self.clock()))

    def _workspace(self, c, wid):
        row = c.execute("SELECT * FROM workspace WHERE id=?", (wid,)).fetchone()
        if not row:
            raise EngineError("workspace_not_found", 404)
        return row

    def _job(self, c, wid, jid):
        row = c.execute("SELECT * FROM job WHERE workspace_id=? AND id=?", (wid, jid)).fetchone()
        if not row:
            raise EngineError("job_not_found", 404)
        return row

    @staticmethod
    def _view(w):
        return {"id": w["id"], "fingerprint": w["fingerprint"], "state": w["state"],
                "blueprint": json.loads(w["blueprint"]), "inventory": json.loads(w["inventory"]),
                "checks": json.loads(w["checks"]), "plan": json.loads(w["plan"]) if w["plan"] else None,
                "created": w["created"], "expires": w["expires"], "mode": "simulation",
                "live_authorized": False}

    @staticmethod
    def _job_view(j):
        return {k: j[k] for k in ("id", "workspace_id", "action", "status", "deadline", "error")}

    def create(self, revision: Revision, idem):
        key_ok(idem)
        with self.write() as c:
            existing = c.execute("SELECT * FROM workspace WHERE create_key=?", (idem,)).fetchone()
            if existing:
                if existing["fingerprint"] != revision.fingerprint:
                    raise EngineError("idempotency_conflict")
                return self._view(existing)
            wid = str(uuid.uuid4())
            c.execute("INSERT INTO workspace(id,create_key,fingerprint,blueprint,state,created) VALUES(?,?,?,?,?,?)",
                      (wid, idem, revision.fingerprint, revision.canonical, "validated", self.clock()))
            self._event(c, wid, None, "created", "validated")
            return self._view(self._workspace(c, wid))

    def get(self, wid):
        with self.write() as c:
            self._reconcile(c, wid)
            return self._view(self._workspace(c, wid))

    def compare(self, before, after):
        # One SQLite transaction: both views belong to the same read boundary.
        with self.write() as c:
            for wid in sorted({before, after}):
                self._reconcile(c, wid)
            return compare_workspaces(self._view(self._workspace(c, before)),
                                      self._view(self._workspace(c, after)))

    def events(self, wid, after=0):
        with self.write() as c:
            self._workspace(c, wid)
            return [dict(x) for x in c.execute(
                "SELECT seq,job_id,event,state,at FROM event WHERE workspace_id=? AND seq>? ORDER BY seq LIMIT 200",
                (wid, after))]

    def enqueue(self, wid, action, idem):
        key_ok(idem)
        if type(action) is not str or action not in ACTION_STATES:
            raise EngineError("invalid_action", 400)
        with self.write() as c:
            self._reconcile(c, wid)
            w = self._workspace(c, wid)
            existing = c.execute("SELECT * FROM job WHERE workspace_id=? AND idem=?", (wid, idem)).fetchone()
            if existing:
                if existing["action"] != action:
                    raise EngineError("idempotency_conflict")
                return self._job_view(existing)
            if c.execute("SELECT 1 FROM job WHERE workspace_id=? AND status IN ('queued','running')",
                         (wid,)).fetchone():
                raise EngineError("workspace_busy")
            if w["state"] not in ACTION_STATES[action]:
                raise EngineError("invalid_transition")
            jid = str(uuid.uuid4())
            c.execute("INSERT INTO job(id,workspace_id,idem,action,status,original_state,deadline) VALUES(?,?,?,?,?,?,?)",
                      (jid, wid, idem, action, "queued", w["state"], self.clock() + JOB_LIMIT))
            self._event(c, wid, jid, "queued", w["state"])
            return self._job_view(self._job(c, wid, jid))

    def job(self, wid, jid):
        with self.write() as c:
            self._reconcile(c, wid)
            return self._job_view(self._job(c, wid, jid))

    def _interrupt(self, c, j, reason):
        uncertain = j["status"] == "running" and j["action"] in ("start", "end")
        state = "cleanup_pending" if uncertain else j["original_state"]
        c.execute("UPDATE job SET status=?,error=? WHERE id=?", (reason, reason, j["id"]))
        c.execute("UPDATE workspace SET state=? WHERE id=?", (state, j["workspace_id"]))
        self._event(c, j["workspace_id"], j["id"], reason, state)

    def _reconcile(self, c, wid):
        w = self._workspace(c, wid)
        j = c.execute("SELECT * FROM job WHERE workspace_id=? AND status IN ('queued','running')",
                      (wid,)).fetchone()
        if j and self.clock() >= j["deadline"]:
            self._interrupt(c, j, "timed_out")
        w = self._workspace(c, wid)
        if w["expires"] is not None and self.clock() >= w["expires"] and w["state"] in ("running", "verifying"):
            j = c.execute("SELECT * FROM job WHERE workspace_id=? AND status IN ('queued','running')",
                          (wid,)).fetchone()
            if j and j["action"] != "end":
                self._interrupt(c, j, "expired")
            c.execute("UPDATE workspace SET state='cleanup_pending' WHERE id=?", (wid,))
            self._event(c, wid, None, "expiry_observed", "cleanup_pending")

    def cancel(self, wid, jid):
        with self.write() as c:
            self._reconcile(c, wid)
            j = self._job(c, wid, jid)
            if j["status"] in ("queued", "running"):
                self._interrupt(c, j, "cancelled")
            return self._job_view(self._job(c, wid, jid))

    def run(self, wid, jid):
        """Claim exactly once. A stale completion cannot resurrect a cancelled job."""
        with self.write() as c:
            self._reconcile(c, wid)
            j = self._job(c, wid, jid)
            if j["status"] != "queued":
                return self._job_view(j)
            token = str(uuid.uuid4())
            action = j["action"]
            snapshot = self._view(self._workspace(c, wid))
            c.execute("UPDATE job SET status='running',claim=? WHERE id=?", (token, jid))
            c.execute("UPDATE workspace SET state=? WHERE id=?", (ACTIVE[action], wid))
            self._event(c, wid, jid, "claimed", ACTIVE[action])
        result, error = {}, None
        try:
            result = self.adapter.execute(action, snapshot)
            if type(result) is not dict or (
                action == "plan" and type(result.get("plan")) is not dict
            ) or (
                action in ("start", "verify", "end") and
                (type(result.get("inventory")) is not list or type(result.get("checks")) is not list
                 or any(type(x) is not dict or type(x.get("passed")) is not bool
                        for x in result["checks"]))
            ):
                raise ValueError("invalid adapter result")
            # This validates serialization before entering the completion transaction.
            encoded(result)
        except SimulationFailure as exc:
            error = "simulated_failure"
            result = {"inventory": exc.inventory}
        except Exception:
            error = "adapter_failure"
        with self.write() as c:
            self._reconcile(c, wid)
            j = self._job(c, wid, jid)
            if j["status"] != "running" or j["claim"] != token:
                return self._job_view(j)
            if error:
                state = "cleanup_pending" if action in ("start", "verify", "end") else "failed"
                # A failed teardown/verification never erases previously known inventory.
                inventory = result.get("inventory", []) if action == "start" else snapshot["inventory"]
                c.execute("UPDATE workspace SET state=?,inventory=? WHERE id=?", (state, encoded(inventory), wid))
            else:
                state = TERMINAL[action]
                if action in ("start", "verify"):
                    if action == "start":
                        self._event(c, wid, jid, "simulation_verification", "verifying")
                    if any(not x["passed"] for x in result["checks"]):
                        state = "cleanup_pending"
                expires = snapshot["expires"]
                if action == "start":
                    expires = self.clock() + snapshot["blueprint"]["workspace"]["duration_minutes"] * 60
                elif action == "end":
                    expires = None
                c.execute("UPDATE workspace SET state=?,inventory=?,checks=?,plan=?,expires=? WHERE id=?",
                          (state, encoded(result.get("inventory", snapshot["inventory"])),
                           encoded(result.get("checks", snapshot["checks"])),
                           encoded(result.get("plan", snapshot["plan"])) if result.get("plan", snapshot["plan"]) is not None else None,
                           expires, wid))
            status = "failed" if error or state == "cleanup_pending" else "succeeded"
            if status == "failed" and error is None:
                error = "check_mismatch"
            c.execute("UPDATE job SET status=?,error=? WHERE id=?", (status, error, jid))
            self._event(c, wid, jid, status, state)
            return self._job_view(self._job(c, wid, jid))
