import { test } from "node:test";
import assert from "node:assert/strict";
import { actions, activeJob, assertSimulation, assertWorkspace, assertEvents, assertJob, checkRows } from "../src/model.ts";
import type { Workspace } from "../src/model.ts";
import { call } from "../src/api.ts";

const workspace = {
  id: "demo", mode: "simulation", live_authorized: false,
  blueprint: { checks: [{ from: "app", to: "service", type: "connectivity", protocol: "tcp", port: 8080, expected: "reachable" }] },
  checks: [],
} as unknown as Workspace;
test("legal actions match engine lifecycle", () => {
  assert.deepEqual(actions("validated"), ["plan","end"]);
  assert.deepEqual(actions("planned"), ["start","end"]);
  assert.deepEqual(actions("running"), ["verify","end"]);
  assert.deepEqual(actions("cleanup_pending"), ["end"]);
  assert.deepEqual(actions("ended"), []);
  assert.deepEqual(actions("unknown"), []);
  assert.equal(activeJob(null), false);
});
test("unrun, observed and inconsistent checks are distinguished", () => {
  assert.equal(checkRows(workspace)[0].outcome, "not recorded");
  const check = workspace.blueprint.checks[0];
  const failure = { ...workspace, checks: [{ ...check, observed:"denied", passed:false, evidence:"simulation" }] } as Workspace;
  assert.equal(checkRows(failure)[0].outcome, "failed");
  assert.equal(checkRows({...failure, checks:[{...failure.checks[0], passed:true} ]})[0].outcome, "not recorded");
  assert.equal(checkRows({...failure, checks:[{...failure.checks[0], evidence:"live"} as never]})[0].outcome, "not recorded");
});
test("rejects unauthorized evidence mode", () => {
  assert.doesNotThrow(() => assertSimulation(workspace));
  for (const value of [{ mode: "live", live_authorized: false }, { mode:"simulation", live_authorized:true }, {}]) {
    assert.throws(() => assertSimulation(value), /simulation only/);
  }
});
test("POST uses same-origin guard, no credentials, redirect denial and idempotency", async () => {
  const transport = (async (path, options) => {
    assert.equal(path, "/v1/workspaces");
    assert.equal(options.headers["X-SpawnReady-Local"], "1");
    assert.equal(options.headers["Idempotency-Key"], "same-key");
    assert.equal(options.credentials, "omit");
    assert.equal(options.redirect, "error");
    return new Response('{"id":"demo"}', { status: 201 });
  }) as typeof fetch;
  assert.deepEqual(await call("/v1/workspaces", {}, "same-key", "POST", transport), {id:"demo"});
});
test("network, rejection and unsafe route errors are safe", async () => {
  await assert.rejects(call("https://example.com"), /local API routes/);
  await assert.rejects(call("/v1/workspaces", undefined, undefined, "GET", (async () => { throw new Error("secret"); }) as typeof fetch), /unavailable/);
  const deny = (async () => new Response('{"error":"malicious raw details"}',{ status:422 })) as typeof fetch;
  await assert.rejects(call("/v1/workspaces", undefined, undefined, "GET", deny), /HTTP 422/);
});


test("malformed backend response is rejected before rendering", () => {
  assert.throws(() => assertWorkspace(null), /Invalid workspace/);
  assert.throws(() => assertWorkspace({...workspace, blueprint: null}), /Invalid workspace/);
  assert.throws(() => assertEvents({mode:"live",events:[],next_after:0}), /Invalid simulated event/);
  assert.throws(() => assertJob({id:"fake",action:"shell"}), /Invalid job/);
});
