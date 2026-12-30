import { assertWorkspace, assertJob, assertEvents } from "./model.ts";
import type { Action } from "./model.ts";

const errors: Record<string, string> = {
  invalid_transition: "That action is no longer available. Refresh the workspace.",
  workspace_not_found: "Workspace not found. Check the ID or create a new workspace.",
  workspace_busy: "Another job is active in this workspace.",
  idempotency_conflict: "That request key was already used for a different operation.",
  invalid_fields: "Blueprint fields do not match the permitted schema.",
  fingerprint_mismatch: "Revision fingerprint does not match the blueprint.",
  local_header_required: "Local request guard rejected the request.",
  body_too_large: "Request exceeds the server's body size limit.",
};
export async function call<T>(path: string, payload?: unknown, key?: string,
  method: "GET" | "POST" = "GET", transport: typeof fetch = fetch): Promise<T> {
  if (!(path.startsWith("/v1/") || path === "/health") || path.includes("://")) {
    throw new Error("Only local API routes are allowed.");
  }
  const headers: Record<string, string> = { Accept: "application/json" };
  if (method === "POST") {
    headers["X-SpawnReady-Local"] = "1";
    headers["Content-Type"] = "application/json";
  }
  if (key) headers["Idempotency-Key"] = key;
  let response: Response;
  try {
    response = await transport(path, { method, headers, redirect: "error",
      credentials: "omit", cache: "no-store", body: payload === undefined ? undefined : JSON.stringify(payload) });
  } catch {
    throw new Error("Local API is unavailable. Start the SpawnReady API and retry.");
  }
  let data: unknown;
  try { data = await response.json(); }
  catch { throw new Error("Local API returned an unreadable response."); }
  if (!response.ok) {
    const code = (data && typeof data === "object" && "error" in data) ? String(data.error) : "";
    throw new Error(Object.hasOwn(errors, code) ? errors[code] : `Request rejected (HTTP ${response.status}).`);
  }
  return data as T;
}
function base(id: string) { return "/v1/workspaces/" + encodeURIComponent(id); }
export const api = {
  create: async (blueprint: unknown, key: string) =>
    assertWorkspace(await call<unknown>("/v1/workspaces", blueprint, key, "POST")),
  workspace: async (id: string) => assertWorkspace(await call<unknown>(base(id))),
  events: async (id: string, after = 0) =>
    assertEvents(await call<unknown>(base(id) + "/events?after=" + after)),
  enqueue: async (id: string, action: Action, key: string) =>
    assertJob(await call<unknown>(base(id) + "/jobs", { action }, key, "POST")),
  readJob: async (id: string, job: string) => assertJob(await call<unknown>(base(id) + "/jobs/" + encodeURIComponent(job))),
  job: async (id: string, job: string, operation: "run" | "cancel") =>
    assertJob(await call<unknown>(base(id) + "/jobs/" + encodeURIComponent(job) + "/" + operation, undefined, undefined, "POST")),
};
