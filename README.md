# SpawnReady

**Cloud infrastructure, ready when you are.**

SpawnReady is an evolving, open-source infrastructure orchestration project for
creating, reproducing and troubleshooting temporary AWS environments. It is
designed for developers, infrastructure engineers and students who need a
working network of services, not just a single cloud-hosted development shell.

> **Development status:** SR-M1, SR-M2 and SR-M5 are merged; SR-M4 has completed offline dashboard build and real loopback browser verification. A
> strict blueprint compiler, durable SQLite jobs, FastAPI/CLI interface and
> deterministic simulation are implemented and exercised locally. No actual
> AWS infrastructure, live Terraform deployment, public dashboard or independent expiry
> service is implemented. There is no public deployment.

## The problem

An infrastructure problem is rarely reproducible from a screenshot or a list of
commands. A developer may need the same subnets, Linux services, firewall rules,
dependencies and software configuration as another developer before they can
even investigate it. Setting up those environments manually takes time; leaving
them running can consume cloud resources and credits.

SpawnReady aims to make a **versioned infrastructure blueprint** the unit of
reproduction. A blueprint describes the intended environment and its expected
behavior. The platform previews the required resources and policy checks,
provisions an authorized workspace, verifies its behavior, and tracks cleanup.
A colleague can eventually fork the same definition, test a change and compare
the resulting configuration and checks.

This is a focused design for reproducible distributed environments and small
cloud troubleshooting exercises. It does not claim to invent cloud sandboxes,
infrastructure as code or remote development environments.

## Example: reproduce a connectivity problem

A developer cannot reach a private service from an application node. Instead
of recreating an entire environment from informal instructions, they would:

1. Define the network, nodes, allowed connections and expected checks in a
   blueprint.
2. Review the proposed AWS resources, estimated cost and security boundaries.
3. Start an explicitly authorized, time-bounded workspace.
4. Run a connectivity check from the application node to the private service.
5. Compare the failing and corrected blueprint revisions, including their
   verification results.
6. Terminate the workspace and confirm that its owned resources are gone.

The diagram is a **planned example**, not a screenshot of a running system.

```mermaid
flowchart LR
  D[Developer] --> W[SpawnReady workspace]
  subgraph VPC[Isolated AWS VPC]
    A[Application node]
    B[Private test service]
    A -->|Allowed connection| B
  end
  W --> A
  W --> T[Validation results]
  A --> T
```

## Target cloud architecture (planned)

```mermaid
flowchart TD
  UI[Local dashboard or CLI] --> API[Python / FastAPI control plane]
  API --> B[Blueprint validation and versioning]
  API --> O[Orchestration and workspace state]
  O --> P[Policy and cost checks]
  P --> R[Terraform plan and approved runner]
  R --> AWS[AWS VPC, EC2, IAM and Systems Manager]
  AWS --> V[Connectivity and resource checks]
  V --> O
  O --> E[Sanitized evidence and cleanup reconciliation]
```

- **Blueprints** define desired infrastructure and expected tests in a portable,
  versioned format. They should be declarative, not arbitrary executable input.
- **Orchestration** manages lifecycle transitions, retries, failures, resource
  ownership and expiration. It will not equate a successful Terraform command
  with a verified healthy workspace.
- **Terraform** expresses the AWS resources in reviewed modules so that
  infrastructure is repeatable and inspectable.
- **Verification** compares expected and observed behavior through bounded
  checks against only the project's own resources.
- **CostGuard** will estimate resource costs, enforce configurable resource
  quotas and prevent launches without an approved plan. Estimates, quotas and
  budget alerts are not a guarantee against charges.
- **Reconciliation** checks actual owned resources after a deployment or
  cleanup rather than trusting only local application state.

### Blueprint example (valid offline contract)

```yaml
schema_version: 1
name: private-service-demo
version: 1
workspace:
  duration_minutes: 60
  region: us-east-2
nodes:
  - name: application
    kind: linux-test-node
  - name: service
    kind: linux-test-node
connections:
  - from: application
    to: service
    protocol: tcp
    port: 8080
checks:
  - type: connectivity
    from: application
    to: service
    protocol: tcp
    port: 8080
    expected: reachable
```

The initial supported topology and schema will be deliberately small. The
service can be a benign test listener rather than a production database.
The blueprint refers only to nodes owned by the same workspace.

## Technology choices

| Layer | Planned technology | Reason |
| --- | --- | --- |
| Control plane | Python, FastAPI | Readable API contracts and an ecosystem for cloud orchestration. |
| AWS integration | Boto3 | AWS resource discovery and authorized operations. |
| Infrastructure | Terraform | Versioned, reviewable infrastructure plans. |
| Networking and compute | AWS VPC, security groups, EC2 | Observe real network boundaries and independently provisioned nodes. |
| Management access | IAM, Systems Manager | Avoid public inbound SSH for the initial design. |
| Workspace persistence | SQLite initially; evaluate DynamoDB/S3 later | Start with a small durable single-user state store; defer distributed infrastructure until needed. |
| Frontend | React, TypeScript | Present actual topology, lifecycle, checks and evidence clearly. |
| CI and tests | pytest, isolated Terraform tests, GitHub Actions | Validate behavior without cloud credentials; publish only genuine results. |
| Observability | Structured logs; CloudWatch where approved | Trace lifecycle events without exposing sensitive data. |
| Optional systems agent | C, only if justified | A bounded Linux diagnostic component could provide lower-level systems insight; Python is sufficient for the initial checks. |

AWS Lambda, SQS, EventBridge and other managed components remain candidates for a
later hosted control plane. No service is selected merely to increase the
technology count. See [architecture](ARCHITECTURE.md) for trust boundaries,
state and recovery decisions.

## What you can run today

SR-M1 implements the following **simulation-only** workflow.

```mermaid
flowchart LR
  C[Local CLI] --> B[Strict blueprint compiler]
  A[Loopback FastAPI] --> B
  B -->|Canonical JSON + SHA-256| S[(SQLite)]
  C --> J[Durable job engine]
  A --> J
  J <--> S
  J --> F[Deterministic fake adapter]
  F -->|Simulated inventory and checks| J
  J -->|Lifecycle evidence| S
```

The engine stores immutable validated intent separately from simulated
observations. A plan can be previewed but grants no live execution authority.

| Local action | Result |
| --- | --- |
| Create | Validated blueprint with deterministic fingerprint |
| Plan | Simulated node/edge count, selected region; live cost unknown |
| Start | Simulated nodes and expected-vs-observed reachability |
| Verify | Simulated checks; mismatch blocks running status |
| End | Simulated inventory cleared; explicit ended state |
| Cancel/timeout | Visible terminal job; uncertain starts/ends require cleanup |

### Quick start (offline)

The CLI and core engine use Python 3.12's standard library. From the repository
root, with no cloud credentials or dependencies:

```bash
python -m app.cli --db .spawnready/demo.sqlite3 create doc/example-blueprint.json --key example-create
```

Use the returned workspace ID for the next commands. Each submit returns a
job ID; run that exact job to process it once. Substitute the actual IDs
rather than the placeholders.

```bash
python -m app.cli --db .spawnready/demo.sqlite3 submit WORKSPACE_ID plan --key plan-1
python -m app.cli --db .spawnready/demo.sqlite3 run WORKSPACE_ID JOB_ID
# Repeat submit/run for start, verify and end, each with a unique key.
python -m app.cli --db .spawnready/demo.sqlite3 get WORKSPACE_ID
python -m app.cli --db .spawnready/demo.sqlite3 events WORKSPACE_ID
```

Expected example: two logical nodes, one allowed connection, two matched
simulated reachability checks, and an empty simulated inventory after end.
See [the reproducible demo](doc/sr-m1-engine.md) for the exact API contracts
and failure/recovery semantics.

### Local simulation dashboard

The React/TypeScript dashboard has a reviewed npm lock, production build,
real loopback API integration and headless browser tests. It displays immutable
blueprint fingerprints, intended topology, queued jobs, expected versus
recorded simulated connectivity, cleanup states and event history. It is
not hosted and cannot operate AWS. See [dashboard evidence](doc/sr-m4-dashboard.md).

With the hash-locked Python environment activated, use two local terminals:

```bash
# Terminal 1, repository root
python -m app.server --db .spawnready/dashboard.sqlite3
# Terminal 2
cd frontend
npm ci --ignore-scripts --no-audit --no-fund
npm test
npm run build
npm run preview
```

Open http://127.0.0.1:4173. Never expose the unauthenticated local services
publicly. The demonstration is simulation only.

### Reproduce, share and compare

Exported revisions are content-addressed blueprint intent, not a snapshot of
AWS resources or permissions. Import creates a separate local workspace; fork
starts a new named version-one blueprint. Compare includes topology and
configuration differences and separately labels last-recorded simulated checks.

```bash
python -m app.cli --db .spawnready/demo.sqlite3 export WORKSPACE_ID > revision.json
python -m app.cli --db .spawnready/demo.sqlite3 import revision.json --key replica-1
python -m app.cli --db .spawnready/demo.sqlite3 fork revision.json --name service-fix --key fork-1
python -m app.cli --db .spawnready/demo.sqlite3 compare WORKSPACE_ID NEW_WORKSPACE_ID
```

See [revision sharing and comparison](doc/sr-m5-sharing.md) for endpoints,
security constraints, verification and a failing-versus-corrected demo.

### FastAPI server and tests

The candidate wheel lock covers Python 3.12, Linux glibc x86-64 and Windows
x86-64. Create an isolated environment and install only the reviewed,
hash-pinned binary artifacts from PyPI when network access is available.
A fresh Linux hash-locked installation passed in CI; Windows verification and comprehensive Python vulnerability review remain pending. Do not bypass the hash lock.

```bash
python -m venv .venv
# Linux: source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install --require-hashes --only-binary=:all: -r requirements.txt
python -B -m unittest discover -s tests -p "test_*.py" -v
python -m app.server --db .spawnready/demo.sqlite3
```

The server binds to 127.0.0.1:8000 only. It is a local development control
plane without authentication; do not expose it publicly. Send
`X-SpawnReady-Local: 1` on mutation requests and an `Idempotency-Key` on
create/submit. The header and Host allowlist are defense in depth, **not**
authentication. Example:

```bash
curl -X POST http://127.0.0.1:8000/v1/blueprints/validate \
  -H 'Content-Type: application/json' -H 'X-SpawnReady-Local: 1' \
  --data-binary @doc/example-blueprint.json
```

The full suite includes schema rejection, deterministic revisions, concurrent
idempotency/claiming, cancellation, simulated timeout/recovery, failed cleanup,
API contracts and CLI round trips. See [testing and evidence](doc/testing.md);
the results are offline only.

### Preserved legacy health handler

The original CloudForge application foundation implements an AWS HTTP API v2
event handler, not the future FastAPI control plane. Its strict local contract:

| Request | Response |
| --- | --- |
| Exact `GET /health` with a supported event | `200`, `{"status":"ok"}` |
| Other method/path or malformed routing fields | `404`, `{"error":"not_found"}` |

The standard-library code requires no AWS credentials or third-party
packages. From the repository root with an appropriate Python executable:

```bash
python -B -m unittest discover -s tests -p "test_handler.py" -v
```

The 19 accepted legacy tests are preserved. To run only those without FastAPI, use `python -B -m unittest discover -s tests -p "test_handler.py" -v`. A redesign preflight on Linux/Python
3.12.16 ran the exact source/test files and all 19 passed locally; see
[verification evidence](doc/testing.md) for attribution, source hashes and
limitations. This is not verification of the planned API, infrastructure,
cloud deployment or dashboard.

## Roadmap

| Milestone | Goal | Status |
| --- | --- | --- |
| SR-M0 | Redesign, specification, architecture and migration | Owner-merged |
| SR-M1 | Validated blueprints, persistent lifecycle state, offline engine | Owner-merged; Linux hash-locked installation verified; security review and Windows remain pending |
| SR-M2 | Reviewed Terraform modules, policy/cost planning and offline tests | Native mock verification passed; no live AWS deployment |
| SR-M3 | Attended, approved AWS provisioning, checks and verified cleanup | Planned; credit and operation approvals required |
| SR-M4 | Dashboard, versioned topology, workspace history | Built and browser-verified in offline simulation |
| SR-M5 | Blueprint sharing, forking and revision comparisons | Offline implementation and tests complete |
| SR-M6 | Recovery, independent expiration enforcement and reconciliation | Planned; prerequisite to unattended sessions |
| SR-M7 | Reproducible demonstration, benchmarks, documentation and release | Planned |

Milestone acceptance is evidence-based. A README checkbox, mock test or
successful plan does not establish a functioning live deployment.

## Security, cost and limitations

- The first working release is single-owner, with small allowlisted Linux
  environments; no public multi-tenant provisioning or arbitrary cloud code.
- Use short-lived or approved AWS identities, narrow permissions, scoped
  resource ownership, encrypted state and secret-free Git history.
- No unapproved AWS API access, apply, destroy, provisioning, or chargeable
  services. Verify actual credits, eligibility, resource prices and account
  limits before any live milestone. The default out-of-pocket limit is CAD $0.
- No unattended live workspace until independent expiry/recovery and cleanup
  have been tested. During attended tests, verify cleanup before ending.
- Real cloud availability, resource cost, performance, network behavior,
  security and cleanup remain unverified until demonstrated.

## Documentation

- [Architecture](ARCHITECTURE.md)
- [Product specification and acceptance criteria](doc/spec.md)
- [Implementation plan and approval gates](doc/implementation-plan.md)
- [Engineering decisions and historical dispositions](doc/decisions.md)
- [Offline engine design, API and demo](doc/sr-m1-engine.md)
- [SR-M2 Terraform candidate and cost preflight](doc/sr-m2-preflight.md)
- [Local dashboard and browser verification](doc/sr-m4-dashboard.md)
- [Verification evidence](doc/testing.md)
- [AWS environment and policy evidence](doc/aws-environment.md)

The repository preserves CloudForge's original history and accepted work.
The previous Terraform redesign draft is retained separately for review; its
old Lambda-specific requirements are not automatically carried forward.

License: [MIT](LICENSE).
