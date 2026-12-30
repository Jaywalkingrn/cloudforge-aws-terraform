# SpawnReady — Product Specification

**Owner:** Jay (Jaywalkingrn)
**Approved direction:** 2026-12-29.
**Scope:** this specification sets target requirements, not authorization.
SR-M1 is separately authorized and under review; live operations and later
milestones retain independent approval gates.

## Product objective

Create reproducible, shareable, temporary AWS infrastructure from versioned
blueprints. Make the primary workflow infrastructure development and
troubleshooting; educational labs are a secondary use case. The first version
serves a single owner on a small, bounded topology. It is not a replacement for
an unrestricted developer workstation or a public cloud hosting service.

## Functional requirements

| ID | Requirement and acceptance direction |
| --- | --- |
| SR-F01 | Strict blueprint schema with explicit schema/version, named approved nodes, region, duration, allowed edges and expected checks. Reject unknown fields/types, invalid references, duplicate IDs, invalid limits, arbitrary commands and prohibited targets. Canonical revision is immutable and reproducible. |
| SR-F02 | Provide documented FastAPI contracts for validating blueprints and creating, inspecting, verifying and ending workspaces. No AWS access in default local mode. Existing legacy handler and tests remain unchanged. |
| SR-F03 | Persist workspace ID, revision, approval status, lifecycle state, operation history, expiry and inventory with restart reconciliation. Test duplicate requests, invalid transitions, concurrent operations, failures and timeouts. |
| SR-F04 | Compile approved topology into reviewed Terraform module inputs. Offline mock tests and static validation check intended graph, network restrictions and ownership. Do not accept executable Terraform or arbitrary code from a blueprint. |
| SR-F05 | Plan resource count, region, runtime and estimated charges before launch. Enforce hard application-side count/type/lifetime limits; missing prices or approval block live operation. Tie exact reviewed plan to approval, invalidate after any material change. |
| SR-F06 | After separate approval, provision an attended AWS workspace and record observed resource IDs and status. Prove reachable and intentionally denied connections in a benign owned test topology. Distinguish failed test from unavailable check. |
| SR-F07 | Terminate only identified project-owned resources; reconcile state and real inventory. Report residual resources and failed cleanup explicitly. No unattended sessions until independent expiry enforcement and recovery are tested, including controller loss. |
| SR-F08 | Display actual workspace lifecycle, blueprint version, planned/observed topology, check results, warnings and cleanup status via dashboard. Label simulation/demo data unmistakably. |
| SR-F09 | Allow a blueprint to be exported, imported, forked and compared across immutable revisions. Share configuration only; exclude credentials, state, private identifiers and execution authority. Compare intent and verified behavior separately. |
| SR-F10 | Collect bounded, sanitized and attributable evidence for testing, diagnosis, release and limitations. Publish only reviewed evidence. |

## Initial blueprint contract (draft)

The implemented offline contract is documented in [SR-M1 engine](sr-m1-engine.md)
and [example blueprint](example-blueprint.json). Version one supports only an allowlisted, small
Linux test topology. No arbitrary scripts, images, destinations, cross-account
targets, public inbound management ports or external scanning; service checks
are scoped to owned workspace nodes. Approved dimensions include node count,
instance class, port/protocol, session duration and region. Set exact limits at
the M1/M2 review, before enabling live use. A new blueprint version requires
revalidation and a new plan.

## Non-functional requirements

- Reproducible offline tests; default test path cannot use AWS credentials or
  launch resources. Verify dependency provenance and pin supported versions.
- Idempotent operations, per-workspace locking, bounded timeouts and persistent
  failure states. Avoid ambiguous automatic retries after cloud errors.
- Guard access and protect secrets/state. Use approved short-lived identities;
  intentionally limited capabilities; no broad unreviewed permissions.
- No live provisioning before credit/eligibility, region, prices, quotas,
  approval and cleanup design are reviewed. Default out-of-pocket cost CAD $0.
  Estimates and budgets do not guarantee spending prevention.
- Build accessible, understandable interfaces; show status and evidence
  together, not decorative dashboards. No screenshot or performance claim
  that lacks runnable implementation and evidence.
- All privileged or destructive operations require separate scope-specific
  approval and resource ownership verification. Preserve existing project
  governance and owner-maintained AGENTS.md.

## Acceptance and verification

The implementation plan defines milestones SR-M0 through SR-M7 with distinct
gates. Minimum release evidence: repeatable validated blueprint; offline unit,
integration and negative tests; approved real small AWS workspace, actual
observed connectivity checks and cleanup; reproducible demonstration; truthful
README with design tradeoffs, screenshots of implemented features, source-bound
results and explicit limitations. Measure real provisioning time, verification
outcomes, failure behavior, teardown time and cost only from approved runs;
record sample size, region, versions and limitations. Do not invent metrics.

## Out of scope initially

Public multi-tenant operation, arbitrary user execution, production SLAs,
internet-facing vulnerable services, general-purpose security scanning,
unlimited resources, self-authorizing live operations, and mandatory C code.
A separate C diagnostic agent is optional if a measured engineering need
justifies it. Broad cloud service adoption is not a success criterion.
