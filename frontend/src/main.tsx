import { useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import { api } from "./api.ts";
import { actions, activeJob, checkRows, explanation } from "./model.ts";
import type { Action, Event, Job, Workspace } from "./model.ts";
import "./style.css";

const demo = {
  schema_version: 1, name: "private-service-demo", version: 1,
  workspace: { region: "us-east-2", duration_minutes: 60 },
  nodes: [{ name: "application", kind: "linux-test-node" }, { name: "service", kind: "linux-test-node" }],
  connections: [{ from: "application", to: "service", protocol: "tcp", port: 8080 }],
  checks: [
    { type: "connectivity", from: "application", to: "service", protocol: "tcp", port: 8080, expected: "reachable" },
    { type: "connectivity", from: "service", to: "application", protocol: "tcp", port: 8080, expected: "denied" },
  ],
};
const date = (seconds: number) => new Date(seconds * 1000).toLocaleString();
function App() {
  const [text, setText] = useState(JSON.stringify(demo, null, 2));
  const [id, setId] = useState("");
  const [workspace, setWorkspace] = useState<Workspace | null>(null);
  const [job, setJob] = useState<Job | null>(null);
  const [resumeJob, setResumeJob] = useState("");
  const [events, setEvents] = useState<Event[]>([]);
  const [cursor, setCursor] = useState(0);
  const [hasMore, setHasMore] = useState(false);
  const [pending, setPending] = useState(false);
  const [message, setMessage] = useState("");
  const gate = useRef(false);
  const retry = useRef<{ input: string; key: string } | null>(null);
  function key(input: string) {
    if (retry.current?.input !== input) retry.current = { input, key: crypto.randomUUID() };
    return retry.current.key;
  }
  async function guarded(task: () => Promise<void>) {
    if (gate.current) return;
    gate.current = true; setPending(true); setMessage("");
    try { await task(); }
    catch (error) { setMessage(error instanceof Error ? error.message : "Unexpected local error."); }
    finally { gate.current = false; setPending(false); }
  }
  async function load(w: Workspace, reset = false) {
    const page = await api.events(w.id, reset ? 0 : cursor);
    if (page.mode !== "simulation") throw new Error("Unexpected event evidence mode.");
    setWorkspace(w); setId(w.id);
    setEvents(old => reset ? page.events : [...old, ...page.events]);
    setCursor(page.next_after); setHasMore(page.events.length === 200);
    if (reset) { setJob(null); setResumeJob(""); }
  }
  const refresh = () => guarded(async () => { if (workspace) await load(await api.workspace(workspace.id)); });
  const queue = (action: Action) => guarded(async () => {
    if (!workspace) return;
    const result = await api.enqueue(workspace.id, action, key(workspace.id + action));
    retry.current = null; setJob(result);
    await load(await api.workspace(workspace.id));
  });
  const mutateJob = (operation: "run" | "cancel") => guarded(async () => {
    if (!workspace || !job) return;
    const result = await api.job(workspace.id, job.id, operation);
    setJob(result); await load(await api.workspace(workspace.id));
  });
  return <main>
    <header className="header"><div><p className="brand">SpawnReady</p><h1>Workspace console</h1>
      <p>Reproduce infrastructure intent, inspect lifecycle and compare expected with recorded outcomes.</p></div>
      <span className="tag">Local simulation · No AWS operations</span></header>
    <section className="panel" aria-labelledby="workspace-inputs">
      <h2 id="workspace-inputs">Open or create a workspace</h2>
      <form onSubmit={e => { e.preventDefault(); void guarded(async () => {
        const w = await api.workspace(id.trim()); await load(w, true); retry.current = null;
      }); }}>
        <label htmlFor="workspace-id">Existing workspace ID</label>
        <div className="input-row"><input id="workspace-id" value={id} onChange={e => setId(e.target.value)} required maxLength={128}/>
          <button disabled={pending} type="submit">Open</button></div>
      </form>
      <form onSubmit={e => { e.preventDefault(); void guarded(async () => {
        let document: unknown;
        try { document = JSON.parse(text); } catch { throw new Error("Blueprint is not valid JSON."); }
        const w = await api.create(document, key("create:" + text));
        await load(w, true); retry.current = null;
      }); }}>
        <label htmlFor="blueprint-json">Blueprint JSON</label>
        <textarea id="blueprint-json" value={text} onChange={e => setText(e.target.value)} rows={8} spellCheck={false} maxLength={32768} />
        <div className="actions"><button type="submit" disabled={pending}>Create simulated workspace</button>
          <button type="button" className="secondary" disabled={pending} onClick={() => setText(JSON.stringify(demo, null, 2))}>Reset example</button></div>
      </form>
    </section>
    <div role="status" aria-live="polite" className="status">{pending ? "Working with local API…" : ""}</div>
    {message && <p role="alert" className="notice">{message}</p>}
    {!workspace ? <section className="panel empty"><h2>No workspace selected</h2><p>Create from the example or open an existing ID to view evidence.</p></section> : <>
      <section className="panel">
        <div className="section-head"><div><p className="muted">Workspace / Revision {workspace.blueprint.version}</p><h2>{workspace.blueprint.name}</h2></div>
          <span className="tag">{workspace.state.replaceAll("_", " ")}</span></div>
        <dl className="metrics"><div><dt>Region</dt><dd>{workspace.blueprint.workspace.region}</dd></div>
          <div><dt>Duration limit</dt><dd>{workspace.blueprint.workspace.duration_minutes} min</dd></div>
          <div><dt>Expires</dt><dd>{workspace.expires === null ? "Not scheduled" : date(workspace.expires)}</dd></div>
          <div><dt>Simulated inventory</dt><dd>{workspace.inventory.length} nodes</dd></div></dl>
        <p className="fingerprint">Revision fingerprint <code>{workspace.fingerprint}</code></p>
        <p>{explanation(workspace.state)}</p>
        <div className="actions">
          {actions(workspace.state).map(action => <button key={action} disabled={pending || activeJob(job)} onClick={() => void queue(action)}>Queue {action}</button>)}
          <button className="secondary" disabled={pending} onClick={() => void refresh()}>Refresh</button>
        </div>
        <form onSubmit={e => { e.preventDefault(); void guarded(async () => {
          const saved = await api.readJob(workspace.id, resumeJob.trim());
          setJob(saved); await load(await api.workspace(workspace.id));
        }); }}>
          <label htmlFor="resume-job">Inspect or resume existing job by ID</label>
          <div className="input-row"><input id="resume-job" value={resumeJob} onChange={e => setResumeJob(e.target.value)} required maxLength={128}/>
            <button type="submit" className="secondary" disabled={pending}>Load job</button></div>
        </form>
        {job && <div className="job"><strong>Job: {job.action} · {job.status}</strong>
          {job.error && <p role="alert">Recorded error: {job.error}</p>}
          <p className="muted">Job ID: <code>{job.id}</code></p>
          <div className="actions"><button disabled={pending || job.status !== "queued"} onClick={() => void mutateJob("run")}>Run queued job</button>
            <button className="secondary" disabled={pending || !activeJob(job)} onClick={() => void mutateJob("cancel")}>Cancel job</button></div>
        </div>}
      </section>
      <div className="columns">
        <section className="panel"><h2>Intended topology</h2><p>Declarative nodes and allowed directed TCP connections; not deployed infrastructure.</p>
          <div className="nodes">{workspace.blueprint.nodes.map(node => <div className="node" key={node.name}>
            <strong>{node.name}</strong><small>{node.kind}</small>
            <span>{workspace.inventory.some(item => item.node === node.name) ? "Simulated inventory" : "No inventory record"}</span></div>)}</div>
          {workspace.blueprint.connections.length === 0 ? <p className="muted">No allowed connections.</p> :
            <ul className="edges">{workspace.blueprint.connections.map(edge => <li key={JSON.stringify(edge)}><strong>{edge.from}</strong><span aria-label="connects to"> → </span><strong>{edge.to}</strong><small>TCP {edge.port}</small></li>)}</ul>}
        </section>
        <section className="panel"><h2>Connectivity checks</h2><p>Recorded simulator observations may be stale. Unrun checks are not failures.</p>
          {checkRows(workspace).length === 0 ? <p>No checks defined.</p> : <div className="table-scroll"><table><thead><tr><th>Path</th><th>Expected</th><th>Observed</th><th>Outcome</th></tr></thead>
            <tbody>{checkRows(workspace).map(check => <tr key={JSON.stringify([check.from, check.to, check.port])}><td>{check.from} → {check.to}<small>TCP {check.port}</small></td><td>{check.expected}</td><td>{check.observed ?? "—"}</td><td><span className={"outcome " + check.outcome.replace(" ", "-")}>{check.outcome}</span></td></tr>)}</tbody></table></div>}
        </section>
      </div>
      <section className="panel"><h2>Simulated lifecycle events</h2><p>Durable event sequence from the local API; no CloudWatch or live telemetry.</p>
        {events.length === 0 ? <p>No events recorded.</p> : <ol className="timeline">{events.map(event => <li key={event.seq}><div><strong>{event.event.replaceAll("_", " ")}</strong><small>{event.state} · sequence {event.seq}</small>{event.job_id && <small>Job: <code>{event.job_id}</code></small>}</div><time>{date(event.at)}</time></li>)}</ol>}
        {hasMore && <button disabled={pending} onClick={() => void refresh()}>Load more events</button>}
      </section>
    </>}
    <footer>Local development console. No authentication. Never expose this service publicly.</footer>
  </main>;
}
const root = document.getElementById("root");
if (!root) throw new Error("Missing app root");
createRoot(root).render(<App />);
