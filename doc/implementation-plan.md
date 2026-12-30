# SpawnReady — Implementation Plan and Approval Register

**2026-12-29:** Jay approved the SpawnReady concept and further design, chose
Python/FastAPI for the primary backend with C only as a justified optional
extension, and authorized the documentation migration. The present work is
SR-M0 only: reviewable documentation changes from the accepted main baseline.
No merge, repo rename, application implementation, new dependencies, CI
activation, AWS access or other operational milestone is authorized here.

The historical CloudForge M0/M1-A acceptance and original requirements remain
available at [the accepted baseline](https://github.com/Jaywalkingrn/cloudforge-aws-terraform/tree/baca41a87cd87ebe635e2ef9478f712f1959324c).
The separately preserved draft [PR #2](https://github.com/Jaywalkingrn/cloudforge-aws-terraform/pull/2)
contains former M1-B work; do not merge automatically or assume its scope
applies to SpawnReady. Existing grants and work orders for CloudForge require
explicit reconciliation before execution against the new requirements. The
owner-maintained AGENTS.md remains unchanged.

## SR-M1 independent implementation authorization

Owner-authorized grant PE-20261229-SR-M1 (December 29, 2026), effective
until SR-M1 is accepted/complete or revoked. Baseline reconciled to
`b060ac7e909bf7a68ce8d794ebb44a7f7c4e6512` after owner-merged, documentation-only
PR #4. Approved scope: strict versioned blueprint validation and immutable
fingerprints, local Python/FastAPI and SQLite lifecycle orchestration, fake
adapter, credential-free tests, reproducible setup and documentation. Review
and pin dependencies, preserve legacy handler/test contract, and record
actual evidence. All work remains offline, CAD $0 incremental spending.
No live AWS/credentials, Terraform engine, dashboard, hosted CI activation,
deployment, later milestones or changes to owner-maintained AGENTS.md. Stop
at readiness for owner acceptance; later milestones require separate approval.
Routine reviewed in-scope publication is authorized subject to the existing
verification and publication safeguards. This does not release other gates.

## Offline destination authorization — 2026-12-30

Owner explicitly reviewed and approved SR-M1 PR #5, merged at
`d81f449ffcd6854cc769cfcdf8ea8533ef2854f8`. Authorization PE-20261230-SR-OFFLINE
covers offline SR-M2, SR-M4 and SR-M5, including routine reviewed PRs and
merges of fully verified in-scope work without repeated approval.
The SR-M1 code baseline was accepted; at that time fresh hash-locked installation, dependency vulnerability review and Windows verification remained outstanding. Subsequent CI verified Linux installation; Windows and comprehensive Python vulnerability review remain pending. CAD $0 incremental budget.
SR-M2: credential-free Terraform modules, trusted inputs, policy/cost
preflight and isolated mock tests. SR-M4: local simulation dashboard.
SR-M5: validated portable revision sharing and comparison. Independent
offline work can progress if another scope is blocked, without claiming
an unmet dependency. No actual AWS access, normal plan/apply/destroy,
CI activation beyond the separately authorized narrow verification exception, cloud credentials/credits or hosted deployment. SR-M3,
SR-M6 and SR-M7 remain gated. Stop at the offline destination or revocation;
do not merge a candidate with unresolved blocking checks.

## Milestone gates

| Milestone | Objective | Status |
| --- | --- | --- |
| SR-M0 | Product specification, architecture, migration | Documentation authorized; review before merge |
| SR-M1 | Offline application and orchestration foundation | Owner-merged in PR #5; Linux hash-locked install verified; Windows/security review pending |
| SR-M2 | Offline Terraform, policy and cost planning | Native mock tests, signature and lock verified; live AWS gated |
| SR-M3 | Controlled live AWS verification | Approval, credit review and per-operation scopes required |
| SR-M4 | Dashboard and evidence presentation | Offline production build and browser verification passed |
| SR-M5 | Reproducibility and collaboration | Offline scope authorized; implemented and tested |
| SR-M6 | Automatic expiry and reliable recovery | Approval required; unattended live sessions blocked until accepted |
| SR-M7 | Reproducible portfolio release | Approval required; evidence-gated |

Each subsequent milestone must be explicitly authorized and recorded here
before implementation. Product design approval is not blanket permission to
deploy, merge, rename, activate a workflow or use credits.

### SR-M0 — documentation migration
- Preserve accepted handler/test source including their exact test contracts,
  license, governance and historical evidence.
- Publish a review branch with truthful product README, concise architecture,
  requirements and new milestone IDs. Record tool/test evidence and status.
- Accept only documentation and no AWS changes. Reconcile manager registry,
  previous work orders, repository naming/redirect and old draft PR after
  review; do not silently activate or carry forward old milestone approvals.

### SR-M1 — offline engine
- Decide supported Python/FastAPI/pytest versions, dependency integrity,
  portable setup and locked dependency policy; do not change global tools.
- Add strict blueprint versioning, validation and canonical fingerprinting,
  local API/CLI contract, durable SQLite state, orchestrator and fake adapter.
- Test allowed and rejected schemas, idempotency, state transitions, concurrency,
  cancellation, timeout, partial failure and restart recovery. Preserve the
  existing handler tests. Credential-free unit/integration suite must pass; no AWS.
- Implementation candidate and evidence: [offline engine](sr-m1-engine.md) and
  [verification](testing.md). Python 3.12/standard-library unittest chosen instead
  of installing pytest; no test dependency needed. Isolated copied-runtime and
  local loopback smoke checks passed. Fresh hash-locked Linux installation subsequently passed in CI; Windows and current comprehensive dependency vulnerability review remain pending; owner explicitly reviewed
  these limitations and approved PR #5 for merge.

### SR-M2 — infrastructure and policy engine
- Choose minimal reviewed Terraform/provider baseline; verify signed checksums,
  dependency origins and lock entries before execution.
- Implement allowlisted module inputs, bounded network and ownership semantics,
  safe subprocess invocation, state isolation/locking, plan fingerprinting,
  negative policy fixtures and a price/limit estimate with unknown-price denial.
- Test using credential-free validation/mock-plan mode in staged isolated
  directories. Review exact job/workflow permissions before separate CI
  activation. Do not create AWS resources.

### SR-M3 — attended controlled AWS verification
- Gate on accepted SR-M2; identify actual credit balance, restrictions, account,
  region, price estimate and quota limits; authorize reader/plan, provisioning
  and teardown separately, with scoped approved identity. Resolve any cost
  uncertainty before launch. No continuously running paid control plane.
- Use a bounded reviewed test blueprint on owned resources. Prove allowed and
  denied internal connections, test health checks, collect sanitized actual
  results, verify plan/state/inventory and record limitations.
- Conduct only attended sessions. Verify teardown through state and cloud
  inventory, and identify residual resources/cost. Stop on ownership or
  cost ambiguity; no unapproved destructive action or broad permissions.

### SR-M4 — dashboard
- Build a React/TypeScript interface for workspace lifecycle, topology,
  blueprint version, check evidence and resource status. Explain why checks
  failed and distinguish expected, observed and mock values.
- Test accessible layout, API contracts, error/empty/loading states, long
  labels, and traceability from displayed results to underlying evidence.
  No unauthenticated public control plane.

### SR-M5 — revision sharing and comparison

Owner authorization PE-20261230-SR-OFFLINE (December 30, 2026) permits
independent offline SR-M2, SR-M4 and SR-M5 work with tested PRs and merges,
without repeat review requests. This does not authorize new dependency
risks, CI activation, live AWS operations, permissions or expenditure.
SR-M5 targets strictly validated portable intent and local simulated evidence.

- Export/import canonical blueprint revisions, fork into a new identity,
  compare topology, configuration and verified outcomes.
- Validate imported content, do not embed secrets/state/cloud credentials or
  transfer approval. Test deterministic diffs, invalid input and isolation.
- Evidence and reproduction: [SR-M5 sharing](sr-m5-sharing.md).

### SR-M6 — independent recovery and expiry
- Design and test an independent recovery/cleanup service with scoped ownership,
  durable execution state, serialization, bounded retries and failure alerts.
  Evaluate hosted queue/worker/scheduling options only with approved costing.
- Simulate lost controller, duplicate events, partial apply, failed teardown
  and stale inventory; verify authorized recovery and real resource absence
  before claiming unattended sessions. SR-M3 attended-only rule remains
  until this milestone is accepted.

### SR-M7 — release and recruiter readiness
- Reproduce the approved demo from a clean checkout, verify docs and links,
  render actual dashboard screenshots, capture sanitized topology,
  measured results, source revision, limitations and verified cleanup.
- README must explain the practical problem, product workflow, architecture,
  technology rationale, instructions, security/cost tradeoffs, testing and
  evidence, not merely list tools. Obtain owner review before claiming release.
- Record only genuine tests and approved measurements. No inflated resume or
  live-service claims.

## Cross-cutting restrictions

Preserve existing AGENTS.md and authorization boundaries, no force pushes or
destructive history operations, no unapproved deletion or dependency changes,
no credentials/state/secret logs in Git, no AWS work beyond separately approved
operations, CAD $0 default out-of-pocket spending. Keep user identities
separate. Document any deviations and obtain review before expanding scope.

### 2026-12-30 — SR-M2 verification checkpoint

Owner additionally authorized narrowly scoped credential-free GitHub Actions verification. Standard public-repository runner only, contents: read, no AWS credentials, OIDC, deployments, paid resources, cache or artifact upload. Run [52738394767](https://github.com/Jaywalkingrn/spawnready/actions/runs/52738394767): signed archive checks, committed Linux provider lock, isolated `fmt`, backend-free readonly `init`, `validate`, and 3/3 mock-plan tests passed; 61/61 actual Python tests passed after fresh hash-locked install. SR-M3 remains unauthorized; no actual AWS access or live deployment.

### 2026-12-30 — SR-M4 verification checkpoint

Credential-free standard-runner CI generated the npm lock (71 dependency entries, all npm registry SHA-512 integrity metadata) and reviewed it before install. Run 52738584102 exposed TypeScript 7 error TS2882 for the CSS side-effect import. Added the Vite client type declarations; [run 52738728953](https://github.com/Jaywalkingrn/spawnready/actions/runs/52738728953) passed npm audit (0 reported vulnerabilities), npm ci with install scripts disabled, production build, the six contract tests, actual loopback client integration, real Chrome browser lifecycle/keyboard/error/mobile tests, and 52/52 Python tests. Reconcile with SR-M2 and rerun the combined backend and frontend suite before merge. No public deployment or live AWS actions.
