# SR-M5 — offline reproducibility and collaboration

## Design and trust boundary

A portable revision envelope contains exactly schema_version (1), fingerprint
(a SHA-256 digest of the canonical blueprint), and blueprint. Import compiles
the strict blueprint again and recomputes the digest. This detects accidental
corruption, not malicious authorship: a digest is not a signature, identity or
approval. No arbitrary attributes, credentials, resource state, approval or
check observations can be transported in an envelope.

Import creates a separate validated local workspace through the existing
idempotency contract. Retrying the same key/intent returns the same workspace;
use a new key to create a new workspace. Fork requires a different valid name,
resets the version to one, and similarly creates a separate workspace.
The new workspace has empty simulated inventory/checks and no plan or expiry.
Blueprint names are labels, not globally unique identifiers.

Revision comparison is deterministic, independent of input list order:
configuration changes and added, removed or changed nodes, connections and
checks. Check identity is source, destination, protocol and port. Comparing two
stored workspaces additionally returns a single SQLite-transaction snapshot of
their last recorded simulated check observations. Added/removed observations
mean evidence availability changed, not pass/fail; outcome changes require
observations on both sides. A missing record is not a failed check. No live
network measurement is performed and stored observations may be stale after
failure or cancellation. Ending a workspace clears its simulated observations.

## Interfaces

All API requests operate through the existing loopback-only FastAPI local
guard; POST requires X-SpawnReady-Local: 1 and JSON content type. Import and
fork also require Idempotency-Key.

| Method and path | Input |
| --- | --- |
| GET /v1/workspaces/{wid}/revision | Stored workspace ID |
| POST /v1/revisions/import | Revision envelope |
| POST /v1/revisions/fork | JSON with revision envelope and name |
| POST /v1/revisions/compare | JSON with before and after revision envelopes |
| POST /v1/workspaces/compare | JSON with before and after workspace IDs |

CLI commands: export WORKSPACE_ID, import FILE --key KEY, fork FILE --name
NAME --key KEY, compare BEFORE_ID AFTER_ID. Use a separate local SQLite file
and redirect export output to a new JSON file, as shown in the README.

## Reproducible failure demonstration

The example blueprint expects application-to-service TCP 8080 to be reachable,
and a second connection to be denied. Run plan/start on the original in local
simulation. Create a second JSON blueprint with connections set to an empty
list and version incremented; preserve the checks. Create a second workspace
using that JSON and a new idempotency key, then run plan/start. The expected
reachable check instead observes denied and the job fails with cleanup_pending.
Compare the two workspace IDs: the allowed edge is removed and its observed
check transitions from passed to failed. Compare before running the second
workspace first: its evidence is absent, not a failure. End each workspace
using the existing CLI lifecycle.

## Actual engineering evidence (2026-12-30)

Executed on Linux with the existing Python 3.12 runtime and installed SR-M1
dependencies, no new external libraries:
```bash
python -B -m unittest discover -s tests -p 'test_*.py' -v
```
52/52 actual unittest methods passed, including all 43 SR-M1 methods and nine
new sharing cases (five pure compiler/comparison methods, three ASGI methods,
one multi-process CLI method). The API suite covers a genuine simulated failure,
not a live connection. Prior accepted AWS IAM/STS checks are unchanged; no AWS
credentials, Terraform execution, AWS resource or CI workflow is required by
this test. Fresh dependency installation, vulnerability review, Windows,
live AWS, dashboard integration and independent expiry remain outside this
evidence.

### Engineering challenges and decisions

- A plain JSON export could accidentally expose operational state or approval.
  Chose an exact allowlisted intent envelope and revalidation. Negative tests
  reject tampering and privileged fields; the round-trip test proves canonical
  ordering and immutable identity.
- Comparing intent alone could make an unrun test look failed. Kept intent and
  recorded simulation outcomes separate, preserved missing evidence as missing,
  and tested before/after actual simulated start with the removed edge.
- A pair of separately read workspaces could disagree under concurrent writes.
  Read both in one existing SQLite write/reconciliation boundary. The new
  workspace isolation and cross-process persistence tests protect the existing
  lifecycle and idempotency semantics.
- No new dependency introduced; OpenAPI routes and CLI use the accepted local
  controls. Digest is tamper detection only; no claim of authenticated sharing.

Owner authorization PE-20261230-SR-OFFLINE; no new spend or AWS access.
