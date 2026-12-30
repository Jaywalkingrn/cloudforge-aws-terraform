# SR-M4 — local dashboard candidate

## Intent and design

React/TypeScript single-page console, separated from the accepted Python
backend. Explicit simulation label, workspace metadata and fingerprint, legal
lifecycle controls with separate queue/run/cancel, reload by workspace and job
ID, topology as accessible node cards and directed allowed-edge list,
expected versus recorded simulated connectivity, and paginated local event
history. No AWS operations, CloudWatch data, public deployment or permission
changes. Missing observations are shown as not recorded; absent inventory is
not proof that an actual resource is absent. A job error and cleanup_pending
are visible rather than represented as success.

The development and preview servers are configured for loopback only with
fixed ports, no CORS, and a same-origin proxy to the existing loopback FastAPI
server. The client sends the existing mutation guard and stable idempotency
key across a failed request retry; it never attaches credentials and rejects
redirects. Local guards are not authentication. Do not use a public listener,
tunnel, hosted preview, or remote access. The backend remains the lifecycle
authority. Dashboard state is observation, not live orchestration.

## Engineering decisions, problems and fixes

- React, TypeScript, Vite and npm cache packages are absent in this executor.
  Node 24.24.0 can execute non-JSX erasable TypeScript; separated the API
  client and view model from JSX to test their actual code without pretending
  a React build occurred. Verified official versions for candidate direct
  dependency pins; no dependency artifacts or transitive lock are verified.
- Missing simulated checks must not be failures. The view model matches the
  immutable intended edge and expected outcome, accepts only consistent
  simulation-labelled results, and separately marks not recorded. The
  loopback integration deliberately removes a permitted edge, observes the
  real simulator transition to cleanup_pending, and verifies the UI model's
  failure classification before simulated end.
- Request retry can otherwise queue/create twice. Client serializes operations
  and reuses the idempotency key until the corresponding request succeeds.
  Backend enforces state transitions/idempotency independently. The user can
  reopen a saved job after a page refresh; job IDs are visible in event history.
- A generic API error could disclose internal or malicious text to the user.
  The client maps allowlisted stable codes to useful messages and otherwise
  reports the HTTP status; request failures are explicit. Browser-rendered
  values are plain React text, not raw HTML.

## Actual tests, 2026-12-30

On Linux Node 24.24.0, six actual Node built-in test methods passed:
```bash
cd frontend
node --test tests/*.test.ts
```
The API client and model were tested without npm dependencies, including malformed response rejection. The attempted npm run build exited 127 at tsc: not found. One additional
actual Node integration test passed against the existing FastAPI 3.12 process
on an isolated ephemeral 127.0.0.1 port and a disposable SQLite database. It
used real local HTTP and the dashboard client; created a simulated workspace,
queued, read and ran plan/start, checked the intentionally failed
connectivity result and cleanup_pending, read events, and ended with empty
simulated inventory. The process was stopped. No real AWS test was executed.

To repeat this integration in a disposable local environment:
```bash
# Terminal 1, repository root; choose a new private disposable DB path.
python -m app.server --db .spawnready/dashboard-test.sqlite3 --port 8000
# Terminal 2
cd frontend
SPAWNREADY_TEST_PORT=8000 node --test tests/loopback.integration.ts
```
Stop the local test server at the end. Use a fresh DB for each run.

## Blocking verification before acceptance

This is a source candidate only. Do not merge or publish as a working UI until:
1. Verify current package origins, release metadata, registry integrity and
   complete transitive lock, review risks and scripts; create a reproducible
   reviewed package-lock.json. Review current vulnerabilities.
2. Install with the reviewed lock in an isolated environment with no AWS
   credentials, no unreviewed install scripts or global tool changes. Run
   npm ci with the reviewed script policy, npm test and npm run build.
3. Run the local preview against the actual isolated backend and verify
   accessible keyboard navigation, status/error announcements, narrow
   mobile viewport, long node/workspace IDs, empty/invalid input, API error
   and connection loss, job recovery, actual simulated lifecycle and
   accurate evidence labels. Capture only genuine screenshots with synthetic
   data. Check the proxy does not listen publicly or follow external routes.
4. Run the combined backend test suite, compare source hashes, document the
   actual build/browser result and keep CI activation separately gated.

Direct pins are candidates drawn from official package/release listings:
[React](https://www.npmjs.com/package/react),
[React DOM](https://www.npmjs.com/package/react-dom),
[TypeScript releases](https://github.com/microsoft/TypeScript/releases),
[Vite](https://www.npmjs.com/package/vite),
[React types](https://www.npmjs.com/package/@types/react) and
[React DOM types](https://www.npmjs.com/package/@types/react-dom).
They are not a lock or a security attestation.

Owner authorization PE-20261230-SR-OFFLINE. No new AWS operations, credentials,
CI workflow activation, spending or release claim.
