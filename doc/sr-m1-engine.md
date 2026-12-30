# SR-M1 — Offline engine design, API and demonstration

## Implemented scope and trust boundary

The engine has no AWS SDK, subprocess-based infrastructure executor, network
probe, Terraform, or cloud credentials. Its only mutable resource is a local
SQLite file. The CLI is standard-library only; FastAPI and Uvicorn are the
local API boundary. The user selects a private database path. The new-file
mode requests Unix 0600 and the parent directory requests 0700; existing
paths, Windows ACLs and filesystem encryption remain the operator's
responsibility. Do not use a shared/untrusted directory or expose the server.
The fake adapter is internal code, not a client-selected plugin.

## Contract and decisions

- JSON schema version 1; names are lowercase 1–32-character slugs, at most
  four logical Linux test nodes, 12 directed TCP edges and 16 checks. Only
  Ohio, ports 1024–65535 and 5–120 minute session intent. These are conservative
  offline limits, not approval of instance types, real traffic or AWS costs.
- Reject extra/missing fields, external references, duplicates, self-edges,
  arbitrary execution, unknown versions and malformed JSON. Payload cap
  32 KiB, nesting cap 8. Canonical sorted JSON and SHA-256 are independent of
  node/edge/check array order. A changed revision requires a new workspace.
- SQLite parameterized SQL, foreign keys, unique operation idempotency per
  workspace, global create key, explicit transactions and a partial unique
  index serialize one active job per workspace. A running claim has a
  unique token; stale completion after cancellation/timeout cannot overwrite
  another job. Each operation persists sanitized fixed-event types, a local
  job ID, state and timestamp. No raw cloud data is collected.
- The client explicitly submits then runs a job. The deterministic fake
  adapter completes the operation without external effects. A failed
  reachability expectation is a failed check, **not** evidence of live
  connectivity. Plan output has unknown live cost and false live authority.
- The deadline is two minutes from submission; queued work can be resumed
  after a restart, running claims are never replayed automatically. Deadline
  and expiry are evaluated on subsequent workspace/job operations; a start
  or end that may have been interrupted becomes cleanup_pending. A hung
  in-process adapter is not forcibly terminated; only the local deterministic
  adapter is supported. No autonomous expiry, background worker, real resource
  reconciliation, or cloud ownership guarantee. SR-M6 remains separate.
- Cancellation and timeout are terminal for that job. A later cleanup uses a
  new operation key. A failed cleanup preserves known simulated inventory.
  Jobs and events survive process restart; no automatic destructive cleanup.

```mermaid
stateDiagram-v2
  [*] --> validated
  validated --> planning: claim plan
  planning --> planned: simulation success
  planned --> provisioning: claim start
  provisioning --> verifying: simulated checks
  verifying --> running: checks match
  running --> verifying: claim verify
  verifying --> cleanup_pending: mismatch or verification failure
  provisioning --> cleanup_pending: interrupted or failed
  running --> cleanup_pending: expiry observed
  cleanup_pending --> ending: explicit cleanup
  running --> ending: explicit end
  ending --> ended: simulated inventory empty
  ending --> cleanup_pending: interrupted or failed
  planning --> failed: adapter failure
  failed --> ending: explicit end
  ended --> [*]
```

Queued cancellation returns to the prior state. The start operation writes a
verification event before its terminal state in the same transaction.
Simulated inventory can never be treated as AWS inventory.

## API

All mutations require `X-SpawnReady-Local: 1`, create and submit also require
`Idempotency-Key`. JSON bodies require application/json. Host allowlist:
127.0.0.1 and localhost. No CORS policy enabling cross-origin requests.
These limits reduce accidental browser access but are not authorization.

| Method and path | Purpose |
| --- | --- |
| GET /health | Offline mode and status |
| POST /v1/blueprints/validate | Canonical document and fingerprint |
| POST /v1/workspaces | Create/deduplicate validated workspace |
| GET /v1/workspaces/{wid} | Current state, simulated plan/inventory/checks |
| POST /v1/workspaces/{wid}/jobs | Body {"action":"plan"} (or start/verify/end), returns job |
| GET /v1/workspaces/{wid}/jobs/{jid} | Persistent job status |
| POST /v1/workspaces/{wid}/jobs/{jid}/run | Claim and execute once |
| POST /v1/workspaces/{wid}/jobs/{jid}/cancel | Cancel queued/running work |
| GET /v1/workspaces/{wid}/events?after=0 | Ordered evidence, up to 200 events/page |

Responses use stable authored error codes; unknown targets 404, invalid
transitions or idempotency conflicts 409, invalid input 400/422, oversized
payload 413, unsupported body type 415, guard failure 403. Creation and
submission return 201/202 even for an identical idempotent replay. They never
create a second workspace or operation for the same key. The API is not
Internet-ready and does not provide multi-tenant access control.

## Reproducible end-to-end demo (standard library)

The following is a CLI script for an empty local test database, requiring
no dependencies, AWS or Terraform. Run from repository root. Each invocation
is a separate process, thereby exercising durable state.

```python
import json, pathlib, subprocess, sys, tempfile

with tempfile.TemporaryDirectory() as directory:
    db = pathlib.Path(directory) / "state.sqlite3"
    def cli(*args):
        output = subprocess.check_output(
            [sys.executable, "-B", "-m", "app.cli", "--db", str(db), *args],
            text=True, timeout=10,
        )
        return json.loads(output)
    w = cli("create", "doc/example-blueprint.json", "--key", "new")
    for action in ("plan", "start", "verify", "end"):
        job = cli("submit", w["id"], action, "--key", action)
        result = cli("run", w["id"], job["id"])
        assert result["status"] == "succeeded"
        state = cli("get", w["id"])
        print(action, state["state"], len(state["inventory"]), state["checks"])
    assert state["state"] == "ended" and not state["inventory"]
```

## Dependency rationale and limitations

Python 3.12 and stdlib unittest are selected to avoid new test dependencies.
FastAPI/Starlette provide the ASGI API; Pydantic and its dependencies are
required by FastAPI, Uvicorn provides a loopback runner. API tests directly
exercise ASGI without httpx. Hash-pinned wheel candidates in requirements.txt
were sourced from their exact PyPI release pages on 2026-12-30 (e.g.
[FastAPI 0.141.1](https://pypi.org/project/fastapi/0.141.1/),
[Pydantic core 2.46.4](https://pypi.org/project/pydantic-core/2.46.4/)).
The lock includes generic Python wheels and the two CPython 3.12 x86-64
native wheels for Linux glibc and Windows. Installed Linux runtime files
were checked against package RECORD hashes and the exact declared dependencies
were copied into a fresh isolated venv (without pip or system site packages).
All 43 tests and two real loopback HTTP checks passed there. This demonstrates
dependency closure in that environment; it is not an independently verified
wheel installation or signed artifact verification. No new package installation
or security scan occurred.
Before acceptance, verify a clean isolated hash-locked install and review
current vulnerability data. Windows runtime and Windows ACLs unverified.

Terraform, IAM/STS runtime, actual costs, hosted CI/CD, CloudWatch, real
networking, public dashboard, and release evidence are separate gated work.
The documented AWS setup evidence remains in aws-environment.md.
