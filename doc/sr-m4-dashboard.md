# SR-M4 — Local simulation dashboard

## Design and verified boundary

React/TypeScript single-page console on the accepted Python backend:
workspace creation/opening, immutable blueprint fingerprints, separate queue/run/cancel
controls, recovery by workspace and job ID, accessible intended-topology node
cards and directed edges, expected vs recorded simulated checks, cleanup and
durable paginated events. Unrecorded checks are not failures; absent simulated
inventory is not proof of real AWS deletion. Both dev and built preview listen
on loopback only and proxy to the local FastAPI service. No cloud credentials,
external targets, public deployment, CloudWatch claims or AWS operations.
The local header is defense in depth, not authentication.

## Engineering challenges and fixes

- The original environment lacked React, TypeScript, Vite and cached npm
  artifacts. Isolated pure TypeScript model/API modules and verified their
  actual code using Node's native test runner; the initial build failed with
  exit 127 (tsc missing). A separately authorized standard free GitHub Actions
  runner generated a candidate lock without executing package scripts
  ([run 52737760244](https://github.com/Jaywalkingrn/spawnready/actions/runs/52737760244)).
  Reviewed all 71 package integrity entries, registry origins and direct pins
  before committing the lock; exact SHA-256 acee5aec85932b977f8f10af1b69b96a9c026abad54c1b1a1661458e93ae6363.
  Reviewed Playwright-core 1.66.1 for actual Chrome integration with the
  runner's system browser; install scripts disabled, no browser artifact upload.
- First actual build failed on TypeScript 7 TS2882: missing CSS side-effect
  import declaration ([run 52738584102](https://github.com/Jaywalkingrn/spawnready/actions/runs/52738584102)).
  Added Vite's client declarations in frontend/src/vite-env.d.ts. Rebuilt and
  verified browser interaction in the next run.
- Missing simulated check results must not appear as failures. The pure view
  model requires simulation-labelled matching evidence; the browser integration
  deliberately removes a permitted edge and proves the resulting failed check,
  cleanup_pending state, restored job access, and empty inventory after end.
- The console serializes requests and uses stable idempotency keys during failed
  retries, maps safe local API error codes, rejects unexpected response mode
  and external redirects. The backend remains lifecycle authority.

## Actual verification (2026-12-30)

[Run 52738728953](https://github.com/Jaywalkingrn/spawnready/actions/runs/52738728953),
head 75e207c6e8cad2dd35cd23425578b8a0a20b87b1: fresh hash-locked Python install
and 52/52 backend tests; npm audit reported zero vulnerabilities; npm ci
with install scripts disabled; six Node contract tests; real TypeScript and
Vite production build; one actual local HTTP API client integration; one
actual Chrome 158 browser integration exercising semantic labels, keyboard
focus, alert/status feedback, invalid JSON and missing workspace errors, maximum
length blueprint/node names, 375px viewport overflow check, simulation-only
badges, job queue/run/reload, deliberate failure, events, and end with empty
simulated inventory. The browser requests were restricted to the preview
origin. These are real browser interactions with a **simulated** infrastructure
backend. They are not a full accessibility audit, visual screenshot review,
cross-browser or live AWS tests. No published screenshots or public deployment.

## Reproduction

Use Python 3.12 and the hash-pinned dependencies in requirements.txt, Node 24,
and the reviewed npm lock. Start the local server with a fresh disposable DB:
```bash
python -m app.server --db .spawnready/dashboard-test.sqlite3 --port 8000
```
In a second terminal:
```bash
cd frontend
npm ci --ignore-scripts --no-audit --no-fund
npm audit --audit-level=moderate
npm test
npm run build
npm run preview
```
Visit http://127.0.0.1:4173 and do not expose services publicly. With an
installed reviewed Chrome binary and the two loopback servers:
```bash
SPAWNREADY_TEST_PORT=8000 npm run test:loopback
SPAWNREADY_CHROME=/path/to/google-chrome node --test tests/browser.integration.ts
```
Use a fresh disposable test DB for each run. Shut down both services after
verification. GitHub Actions workflow uses standard public-runner only,
contents:read, commit-pinned setup/checkout actions, feature-branch-only
trigger, and no AWS credentials, OIDC, deployment, cache or artifact upload.
SR-M3, SR-M6 and SR-M7 remain gated. No paid resource or spend.
