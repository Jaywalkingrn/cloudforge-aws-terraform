export type Action = "plan" | "start" | "verify" | "end";
export type Edge = { from: string; to: string; protocol: "tcp"; port: number };
export type Check = Edge & { type: "connectivity"; expected: "reachable" | "denied" };
export type Observation = Check & { observed: "reachable" | "denied"; passed: boolean; evidence: "simulation" };
export type Blueprint = {
  schema_version: 1; name: string; version: number;
  workspace: { region: string; duration_minutes: number };
  nodes: { name: string; kind: string }[]; connections: Edge[]; checks: Check[];
};
export type Workspace = {
  id: string; fingerprint: string; state: string; blueprint: Blueprint;
  inventory: { node: string; kind: string; status: string }[];
  checks: Observation[]; plan: unknown; created: number; expires: number | null;
  mode: "simulation"; live_authorized: false;
};
export type Job = { id: string; workspace_id: string; action: Action; status: string; error: string | null; deadline: number };
export type Event = { seq: number; job_id: string | null; event: string; state: string; at: number };
const states: Record<Action, readonly string[]> = {
  plan: ["validated"], start: ["planned"], verify: ["running"],
  end: ["validated", "planned", "running", "failed", "cleanup_pending"],
};
export const actions = (state: string): Action[] =>
  (Object.keys(states) as Action[]).filter(action => states[action].includes(state));

export const edgeKey = (edge: Edge) => [edge.from, edge.to, edge.protocol, edge.port].join(":");
export function checkRows(workspace: Workspace) {
  return workspace.blueprint.checks.map(check => {
    const observation = workspace.checks.find(item => edgeKey(item) === edgeKey(check)
      && item.evidence === "simulation" && item.expected === check.expected
      && (item.observed === "reachable" || item.observed === "denied")
      && item.passed === (item.observed === item.expected));
    return { ...check, observed: observation?.observed ?? null,
      outcome: observation ? (observation.passed ? "passed" : "failed") : "not recorded" };
  });
}
export function assertSimulation(value: unknown) {
  if (!record(value) || value.mode !== "simulation" || value.live_authorized !== false) {
    throw new Error("Unsupported evidence mode. This console accepts simulation only.");
  }
}
function record(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}
function string(value: unknown): value is string { return typeof value === "string"; }
function finite(value: unknown): value is number { return typeof value === "number" && Number.isFinite(value); }
function edge(value: unknown): boolean {
  return record(value) && string(value.from) && string(value.to) &&
    value.protocol === "tcp" && Number.isInteger(value.port);
}
function check(value: unknown): boolean {
  return record(value) && edge(value) && value.type === "connectivity" &&
    (value.expected === "reachable" || value.expected === "denied");
}
export function assertWorkspace(value: unknown): Workspace {
  if (!record(value)) throw new Error("Invalid workspace response.");
  assertSimulation(value);
  const b = value.blueprint;
  if (!string(value.id) || !string(value.fingerprint) || !string(value.state)
    || !finite(value.created) || !(value.expires === null || finite(value.expires))
    || !record(b) || b.schema_version !== 1 || !string(b.name) || !finite(b.version)
    || !record(b.workspace) || !string(b.workspace.region) || !finite(b.workspace.duration_minutes)
    || !Array.isArray(b.nodes) || !b.nodes.every(n => record(n) && string(n.name) && string(n.kind))
    || !Array.isArray(b.connections) || !b.connections.every(edge)
    || !Array.isArray(b.checks) || !b.checks.every(check)
    || !Array.isArray(value.inventory) || !value.inventory.every(n => record(n) && string(n.node))
    || !Array.isArray(value.checks) || !value.checks.every(check)) {
    throw new Error("Invalid workspace response.");
  }
  return value as unknown as Workspace;
}
export function assertJob(value: unknown): Job {
  if (!record(value) || !string(value.id) || !string(value.workspace_id)
    || !string(value.action) || !Object.hasOwn(states, value.action) || !string(value.status)
    || !(value.error === null || string(value.error)) || !finite(value.deadline)) {
    throw new Error("Invalid job response.");
  }
  return value as unknown as Job;
}
export type EventPage = { events: Event[]; next_after: number; mode: "simulation" };
export function assertEvents(value: unknown): EventPage {
  if (!record(value) || value.mode !== "simulation" || !finite(value.next_after)
    || !Array.isArray(value.events) || !value.events.every(e => record(e)
      && finite(e.seq) && (e.job_id === null || string(e.job_id)) && string(e.event)
      && string(e.state) && finite(e.at))) {
    throw new Error("Invalid simulated event response.");
  }
  return value as unknown as EventPage;
}
export const activeJob = (job: Job | null): boolean =>
  job !== null && ["queued", "running"].includes(job.status);
export function explanation(state: string) {
  if (state === "cleanup_pending") return "A check, job or expiry requires cleanup. Review the recorded events; ending this simulated workspace clears its inventory.";
  if (state === "failed") return "A job failed. Review its error and event history before ending the simulated workspace.";
  if (state === "ended") return "The simulator reports an ended workspace. This is not proof of real AWS resource deletion.";
  return "Only legal lifecycle actions are available. Queue an action, then explicitly run it.";
}
