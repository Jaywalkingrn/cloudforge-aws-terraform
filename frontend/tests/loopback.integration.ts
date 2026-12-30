import { test } from "node:test";
import assert from "node:assert/strict";
import { api } from "../src/api.ts";
import { checkRows } from "../src/model.ts";

test("dashboard API client against actual isolated local FastAPI process", async () => {
  const port = Number(process.env.SPAWNREADY_TEST_PORT);
  assert.ok(Number.isInteger(port) && port >= 1024 && port <= 65535, "Set explicit isolated loopback port");
  const native = globalThis.fetch;
  globalThis.fetch = (async (path, options) => {
    assert.equal(typeof path, "string");
    assert.ok(String(path).startsWith("/v1/"));
    return native("http://127.0.0.1:" + port + String(path), options);
  }) as typeof fetch;
  try {
    const blueprint = {
      schema_version: 1, name: "dashboard-integration", version: 1,
      workspace: { region: "us-east-2", duration_minutes: 5 },
      nodes: [{name:"a",kind:"linux-test-node"}, {name:"b",kind:"linux-test-node"}],
      connections: [],
      checks: [{type:"connectivity",from:"a",to:"b",protocol:"tcp",port:8080,expected:"reachable"}],
    };
    const w = await api.create(blueprint, "dashboard-create");
    assert.equal(w.state, "validated");
    assert.equal(checkRows(w)[0].outcome, "not recorded");
    const plan = await api.enqueue(w.id, "plan", "dashboard-plan");
    assert.equal((await api.readJob(w.id, plan.id)).status, "queued");
    assert.equal((await api.job(w.id, plan.id, "run")).status, "succeeded");
    const start = await api.enqueue(w.id, "start", "dashboard-start");
    assert.equal((await api.job(w.id, start.id, "run")).status, "failed");
    const failed = await api.workspace(w.id);
    assert.equal(failed.state, "cleanup_pending");
    assert.equal(checkRows(failed)[0].outcome, "failed");
    const recorded = await api.events(w.id);
    assert.equal(recorded.mode, "simulation");
    assert.ok(recorded.events.some(e => e.event === "failed"));
    assert.deepEqual((await api.events(w.id, recorded.next_after)).events, []);
    const end = await api.enqueue(w.id, "end", "dashboard-end");
    assert.equal((await api.job(w.id, end.id, "run")).status, "succeeded");
    assert.equal((await api.workspace(w.id)).inventory.length, 0);
  } finally { globalThis.fetch = native; }
});
