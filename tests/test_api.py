"""Exercise the actual FastAPI ASGI application without an HTTP client/socket."""
import asyncio
import json
import tempfile
import unittest
from pathlib import Path

from app.api import create_app
from app.blueprint import MAX_BODY
from test_blueprint import sample


async def request(app, method, path, *, body=None, raw=None, headers=None, host="localhost", query=b""):
    payload = raw if raw is not None else (json.dumps(body).encode() if body is not None else b"")
    h = [(b"host", host.encode())]
    if body is not None:
        h.append((b"content-type", b"application/json"))
    if headers:
        h.extend((k.lower().encode(), v.encode()) for k, v in headers.items())
    scope = {"type": "http", "asgi": {"version": "3.0", "spec_version": "2.4"},
             "http_version": "1.1", "method": method, "scheme": "http", "path": path,
             "raw_path": path.encode(), "query_string": query, "root_path": "",
             "headers": h, "client": ("127.0.0.1", 12345), "server": ("localhost", 8000)}
    sent = False
    messages = []

    async def receive():
        nonlocal sent
        if not sent:
            sent = True
            return {"type": "http.request", "body": payload, "more_body": False}
        await asyncio.Future()

    async def send(message):
        messages.append(message)

    await asyncio.wait_for(app(scope, receive, send), timeout=5)
    start = next(m for m in messages if m["type"] == "http.response.start")
    body = b"".join(m.get("body", b"") for m in messages if m["type"] == "http.response.body")
    try:
        parsed = json.loads(body)
    except ValueError:
        parsed = body.decode()
    return start["status"], parsed, dict(start["headers"])


class ApiTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.app = create_app(Path(self.tmp.name) / "db.sqlite")
        self.local = {"X-SpawnReady-Local": "1"}

    async def post(self, path, body=None, key=None, **kwargs):
        headers = {**self.local, **kwargs.pop("headers", {})}
        if key:
            headers["Idempotency-Key"] = key
        return await request(self.app, "POST", path, body=body, headers=headers, **kwargs)

    async def get(self, path, **kwargs):
        return await request(self.app, "GET", path, **kwargs)

    async def test_full_http_lifecycle(self):
        s, h, headers = await self.get("/health")
        self.assertEqual((s, h["mode"]), (200, "simulation"))
        self.assertEqual(headers[b"cache-control"], b"no-store")
        s, r, _ = await self.post("/v1/blueprints/validate", sample())
        self.assertEqual(s, 200)
        s, w, _ = await self.post("/v1/workspaces", sample(), key="create")
        self.assertEqual(s, 201)
        self.assertEqual(w["fingerprint"], r["fingerprint"])
        base = f'/v1/workspaces/{w["id"]}'
        for action in ("plan", "start", "verify", "end"):
            s, job, _ = await self.post(base + "/jobs", {"action": action}, key=action)
            self.assertEqual(s, 202)
            s, result, _ = await self.post(base + f'/jobs/{job["id"]}/run')
            self.assertEqual((s, result["status"]), (200, "succeeded"))
            s, read, _ = await self.get(base + f'/jobs/{job["id"]}')
            self.assertEqual(read, result)
        s, final, _ = await self.get(base)
        self.assertEqual((s, final["state"], final["inventory"]), (200, "ended", []))
        s, events, _ = await self.get(base + "/events")
        self.assertTrue(events["events"])
        s, empty, _ = await self.get(base + "/events", query=f'after={events["next_after"]}'.encode())
        self.assertEqual(empty["events"], [])

    async def test_invalid_and_duplicate_body_is_not_echoed(self):
        for raw, code, expected_status in [
            (b'{"secret":"do-not-echo"}', "invalid_fields", 422),
            (b'{"secret":"a","secret":"b"}', "duplicate_json_key", 422),
            (b' ' * (MAX_BODY + 1), "body_too_large", 413),
        ]:
            with self.subTest(code=code):
                s, result, _ = await self.post("/v1/blueprints/validate", raw=raw,
                                               headers={"content-type": "application/json"})
                self.assertEqual((s, result), (expected_status, {"error": code}))

    async def test_mutation_guard_and_host_allowlist(self):
        s, result, _ = await request(self.app, "POST", "/v1/workspaces", body=sample())
        self.assertEqual((s, result), (403, {"error": "local_header_required"}))
        s, _, _ = await self.get("/health", host="external.example")
        self.assertEqual(s, 400)
        s, result, _ = await self.post("/v1/blueprints/validate", raw=b'{}')
        self.assertEqual((s, result), (415, {"error": "json_required"}))

    async def test_idempotency_and_cancel_contract(self):
        s, result, _ = await self.post("/v1/workspaces", sample())
        self.assertEqual((s, result), (422, {"error": "invalid_request"}))
        s, w, _ = await self.post("/v1/workspaces", sample(), key="create")
        s, w2, _ = await self.post("/v1/workspaces", sample(), key="create")
        self.assertEqual(w, w2)
        d = sample()
        d["version"] = 2
        s, result, _ = await self.post("/v1/workspaces", d, key="create")
        self.assertEqual((s, result), (409, {"error": "idempotency_conflict"}))
        base = f'/v1/workspaces/{w["id"]}'
        s, j, _ = await self.post(base+"/jobs", {"action": "plan"}, key="plan")
        s, result, _ = await self.post(base+f'/jobs/{j["id"]}/cancel')
        self.assertEqual((s, result["status"]), (200, "cancelled"))
        s, result, _ = await self.post(base+f'/jobs/{j["id"]}/run')
        self.assertEqual(result["status"], "cancelled")
        s, result, _ = await self.get("/v1/workspaces/not-a-workspace")
        self.assertEqual((s, result), (404, {"error": "workspace_not_found"}))
