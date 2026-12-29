# SpawnReady — Architecture

**Status:** Owner-approved product direction and design roadmap (2026-12-29).
Documentation-only migration is under review. The existing CloudForge handler
is retained; none of the proposed components below is implemented or deployed.

## Purpose and boundary

Reproduce small AWS infrastructure environments from versioned declarative
blueprints, verify expected behavior, compare revisions and reliably reconcile
owned resources. The first release is single-owner, not an untrusted public
multi-tenant service. A workspace is a bounded resource graph and a lifecycle
record, not an unrestricted shell or arbitrary AWS account.

```mermaid
flowchart TD
  UI[Local UI / CLI] --> API[FastAPI control plane]
  API --> BP[Validated immutable blueprint revision]
  API --> DB[(Local SQLite job / workspace state)]
  API --> Q[Durable orchestration jobs]
  Q --> PG[Policy, quotas, cost and approval gate]
  PG --> TW[Trusted Terraform worker]
  TW --> ST[(Isolated protected Terraform state)]
  TW --> VPC[AWS workspace VPC and owned nodes]
  VPC --> VR[Bounded verification runner]
  VR --> DB
  Q --> RC[Cleanup and reconciliation]
  RC --> ST
  RC --> VPC
```

Logical components, not a deployed topology. Start with a local control plane
and runner; a hosted control plane or managed queue is a distinct future
milestone. Explicitly choose runtime/dependency versions after review rather
than silently inheriting the former Lambda runtime.

## Components and contracts

| Component | Responsibility |
| --- | --- |
| API and CLI | Create immutable blueprint revisions, read workspace state, submit requests and display progress. Bind local API to loopback initially. |
| Blueprint compiler | Strict versioned schema, bounded size, allowlisted types and regions, unique node names, valid intra-workspace references; generate trusted module inputs, never arbitrary HCL or shell from user input. |
| Job engine | Persistent states and event history, idempotency keys, per-workspace serialization, bounded timeouts/retries, explicit failed/cleanup-pending states, restart reconciliation. |
| Policy and cost gate | Check topology, approved resource limits, lifetime, expected costs and owner approval bound to the exact plan and workspace. Fail closed on incomplete information. |
| Terraform worker | Invoke pinned tools without shell interpolation, isolate per-workspace working directory/state, respect locks, record resource IDs and sanitized plan summary; do not disable locking or silently adopt resources. |
| Verification runner | Bounded internal connectivity, health and policy checks against registered owned nodes. Report expected versus observed with timestamps and explicit unknown/failure. |
| Cleanup reconciler | Correlate workspace ID, account, region, state and cloud inventory; review destructive scope, confirm deletion and flag residual costs/resources. |
| Dashboard | Explain topology, intent versus observation, deployment events, check outcomes and cleanup evidence; no simulated data presented as live. |

## Workflow and failure handling

Planned workspace states:
`draft → validated → planned → approved → provisioning → verifying → running`.
Failure, cancellation and expiry transition to visible recovery/cleanup
states; destruction is not success until reconciliation confirms it. A failed
or ambiguous launch is never silently re-applied. Restart recovery reads
durable workspace state and observed inventory before choosing a safe next
action. A plan becomes invalid when its blueprint, inputs, state or approval
changes. State transitions and idempotency are tested before real AWS access.

## Initial AWS topology (proposed)

A reviewed region (candidate ca-central-1), one owned VPC, small bounded
Linux EC2 topology and security groups scoped to approved inter-node
connections. No public inbound SSH. Management uses Systems Manager only
when managed-node identity and outbound endpoint connectivity are verified.
Private networking paths, interface endpoint or public-IP costs, and any
management egress must be explicitly reviewed; an isolated subnet does not
automatically have Systems Manager connectivity. Avoid an always-on NAT
gateway or other idle paid resource unless specifically justified and
approved. The preferred first verification can use a management/application
node and a private test-service node with no arbitrary code execution.

Maintain a unique workspace identifier and resource inventory, with a project
and workspace ownership boundary. Shared account resources are not adopted or
changed. Use dedicated least-privilege identities, protected state outside
Git, explicit plan review, and no unapproved credential handling. Do not trust
a user-supplied tag alone as proof of ownership.

## Local versus hosted execution

Local mode uses isolated fake provider fixtures, SQLite, and deterministic
tests. Reviewed Terraform schema and mock/plan checks must not provision
resources. A real deployment is attended and separately authorized; plan
creation with real AWS access, apply and teardown are distinct operational
gates. The local controller may disappear, therefore it cannot guarantee
expiry alone. Before unattended use, design and verify an independent
scheduled recovery/cleanup path with scoped identity, locks, retries,
observable failure alerts and actual resource inventory checks. Only then
consider managed queues/workers, remote state, and an authenticated hosted API.

## Evidence, state and privacy

State and plans can contain sensitive data; do not commit them, including
backup files or raw output. Protect local state and future remote state with
access control, encryption, locking and retention review. Logs use bounded
structured fields and correlation IDs; exclude credentials, arbitrary input,
secrets and personal data. Store sanitized check results and actual observed
resource IDs privately; publish only reviewed evidence. A test of the mock
adapter is not evidence of a live AWS result.

## Evolution and trade-offs

Python/FastAPI is the core. C is optional for a genuinely justified bounded
diagnostic component, subject to memory-safety, input bounds and separate
review. React/TypeScript is planned after lifecycle correctness. Avoid
distributed queues, independent schedulers and remote dashboards until they
address demonstrated constraints; unattended sessions specifically require
independent tested recovery. Keep legacy CloudForge code, accepted test
contracts and historical records intact while the new API is built separately.
