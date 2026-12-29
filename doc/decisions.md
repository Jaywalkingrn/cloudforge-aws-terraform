# SpawnReady — Engineering Decisions and Historical CloudForge Record

## Redesign decisions (2026-12-29)

- **SR-D01 Product:** versioned, reproducible bounded AWS environments for
  infrastructure development/troubleshooting; educational labs secondary.
- **SR-D02 Core:** Python + FastAPI and Boto3 for orchestration; Terraform for
  infrastructure. Keep the accepted legacy handler unchanged. Optional C
  diagnostic agent only if justified and separately reviewed.
- **SR-D03 Execution:** start local and single-owner, with SQLite and explicit
  lifecycle/approval state. Separate mock/offline checks from live evidence.
- **SR-D04 Budget:** CAD $0 out-of-pocket default. Verify credits, pricing and
  allowed services; estimates cannot guarantee cost. Initial live runs attended,
  independently reconciled; unattended sessions require tested independent
  recovery and expiry enforcement.
- **SR-D05 Migration:** preserve Git history, accepted source and prior draft
  work without automatically merging it. Old Lambda-specific milestones,
  versions and authorization scopes are historical, not approvals or selected
  dependencies for the new project. Preserve security/tool integrity and
  owner-review requirements and evaluate actual dependency compatibility
  before any new implementation.
- **SR-D06 Evidence:** documentation approval covers documentation only.
  Publish verified results with limitations; do not present conceptual diagrams
  as live product screens.

---

The original CloudForge decisions below are preserved for audit. Their status
and planned technology baseline apply to the former product only.

# CloudForge — Decisions and Security Dispositions

**Status:** Owner-selected decisions; local M1-A owner-accepted December 1, 2026. M1-B and later milestones remain unapproved.
**Recorded:** November 25, 2026.

### D01 — Minimal architecture

Use one small Terraform service root, API Gateway HTTP API, Python Lambda, dedicated IAM execution role, and bounded CloudWatch logs. Add modules only when actual reuse warrants them. Exclude application frameworks, databases, VPCs, and speculative services.

### D02 — Governance and documentation

Milestone approvals are independent. Keep `AGENTS.md` owner-maintained and the architecture overview stable. Detailed requirements, decisions, implementation progress, operations, and verifiable evidence belong under `doc/`.

All sandbox, publishing, credential, deletion, installation, and AWS approval restrictions remain in force.

### D03 — Git security disposition

Select Git **2.56.1.windows.1**. The active agent runtime independently reports that version from `C:\Program Files\Git\cmd\git.exe`.

Git 2.56.1 includes fixes for the November 10, 2026 advisories. This disposition is supported by the [Git security announcement](https://github.blog/open-source/git/git-security-vulnerabilities-announced-7/), updated November 17.

This closes the identified version gap for those advisories; it does not certify all bundled Git copies or future advisories. Do not replace bundled executables.

Owner-reported upgrade date: November 25, 2026. Preservation of author identity is owner-provided evidence.

### D04 — PowerShell compatibility and security

Maintain script compatibility with Codex PowerShell 7.6.9 and owner PowerShell 7.7.0. Prefer patched 7.7.0 where accessible.

PowerShell 7.6.9 is affected by CVE-2026-122985; Microsoft lists patched releases 7.6.10 and 7.7.0 in its [official advisory](https://github.com/PowerShell/Announcements/blob/main/pwsh/2026/11/CVE-2026-122985.md).

Compatibility acceptance does not mean 7.6.9 is patched. Record which shell actually executes checks. Leave bundled Codex executables unchanged; do not alter permissions, profiles, or global configuration.

### D05 — Tool selection and portability

Retain Python 3.14.10, Terraform 1.17.2, Trivy 0.76.2, and Cosign 3.1.5, subject to documented dependency/advisory review.

Use verified absolute paths supplied through script parameters. Do not hardcode personal paths into implementation defaults. Temporary process environment changes must be restored.

Owner-reported integrity checks and independently observed version checks are separate evidence classes.

### D06 — Dependency verification gates

During M1, before dependency execution:

- Review official release notes/security advisories for retained tools and providers.
- Verify provider signed checksums and commit Windows/Linux lock entries.
- Verify every action’s exact upstream release SHA, advisory status, and runner compatibility.
- Record evidence and disposition; stop for review if a selected dependency is unsuitable.

Proposed providers: AWS 6.74.0 and Archive 2.8.1.

Proposed action releases: checkout 7.0.1, setup-python 7.1.0, setup-terraform 4.0.1. Their release SHAs have not yet been verified for implementation.

### D07 — Offline testing and state separation

M1/M2 require no AWS credentials, API access, or infrastructure creation. Initial dependency downloads are distinct from offline verification.

Use disposable staged source, fresh metadata, isolated child environments, mocked AWS providers, and a verified provider mirror. Validate full configuration separately from backend-free mocked execution. Repeat after S3 introduction.

Do not edit production backend configuration to run tests.

### D08 — ZIP claims

Local repeat-build reproducibility and cross-platform byte identity are separate claims. Test and report them separately. Do not infer either from functional tests alone.

### D09 — Region and M3 state

Select `ca-central-1`, subject to M3 availability/cost review. Use private encrypted versioned S3 state with native locking and one application state key.

Bootstrap state stays protected outside Git. Existing shared resources remain externally owned unless adoption is separately approved.

### D10 — OIDC and existing resource protection

Use a dedicated planning role with explicit cloud reads, exact state-read access, and exact lock-object operations. Deny state writes; grant no infrastructure mutation capability.

Reference an existing GitHub OIDC provider without taking ownership or altering it. Stop on resource collisions.

Use owner-run apply/teardown. GitHub environment `cloudforge-plan` has Jay as sole required reviewer, with self-review prevention disabled. Manual workflow approval does not authorize deployment.

### D11 — Artifact and evidence handling

Keep state, plans, credentials, generated deployment packages, and unsanitized logs out of Git and public CI artifacts. Commit dependency locks and reviewed sanitized evidence only.

A green CI run is not deployment evidence.

### D12 — Development cadence and portfolio gate

Develop primarily Saturday and Sunday, with sessions sized to actual work. Do not manufacture commits, activity, elapsed duration, or results. Do not leave resources running solely to fit the schedule.

M4 requires real M3 deployment and cleanup evidence. Claims must distinguish a historical verified deployment from a currently running service.

### D13 — M1-A tool review and limited execution disposition

Review performed during the scheduled session triggered at `2026-11-28T20:12:32.788Z`.

- [Python 3.14.10 release notes](https://www.python.org/downloads/release/python-31410/) describe the expedited CA-distrust fix and tar/cookie fixes. The [release index](https://www.python.org/downloads/) lists 3.14.10 as the latest released 3.14 patch returned during this review. The [current 3.14 changelog](https://docs.python.org/3.14/whatsnew/changelog.html) also lists unreleased security fixes; latest released does not mean free of known defects.
- Reviewed next-release changes include XML/compression, archive/path handling, networking, FIPS hashing, and bytearray initialization. The [bytearray issue](https://github.com/python/cpython/issues/158928) requires hostile iterator behavior. M1-A uses repository-owned tests, JSON dictionaries, fixed regular expressions, and stdout; it performs no XML parsing, archive extraction, compression, network operations, FIPS hashing, or bytearray iterator initialization. This is a limited offline-use disposition, not approval for deployment or arbitrary input processing by those affected APIs. Reassess if usage changes.
- The [PSF security page](https://www.python.org/dev/security/) directs readers to its advisory database and mailing list. The CPython repository's empty GitHub advisories page is not evidence of no vulnerabilities. The database directory returned an older partial listing and the mailing-list page did not expose current messages; a complete advisory-database audit was not established. Release/changelog evidence supports only the limited disposition above.
- [Microsoft's PowerShell advisory](https://github.com/PowerShell/Announcements/blob/main/pwsh/2026/11/CVE-2026-122985.md) confirms 7.6.9 is affected by XML external-entity denial of service. Initial read-only preflight used that bundled shell; subsequent Python and Git verification explicitly used `C:\Windows\System32\cmd.exe`. No XML was parsed, and no bundled binary or global setting was changed. A patched owner PowerShell path remains unverified.
- The [Git security announcement](https://github.blog/open-source/git/git-security-vulnerabilities-announced-7/) identifies 2.56.1 as patched for the listed November advisories. The independently executed system Git is 2.56.1.windows.1. Use its explicit path, not the older bundled copy, for verification.

No tools were installed or upgraded. Prior installer integrity remains owner-provided evidence. Provider, Terraform, CI-action, Trivy, and Cosign reviews remain future gates outside M1-A. No blanket security clearance is asserted.

### D14 — M1-A application design

Use exact payload-v2 method/raw-path matching with deterministic JSON health and 404 responses. Missing or malformed JSON routing objects fail closed to 404 rather than raising an attribute error. Query data never changes the route.

Use JSON stdout directly to avoid changing logging configuration for other code in a reused Lambda process. Correlate through a bounded ASCII Lambda-context ID, never a request header or event ID. Log only an allowlist of fields; tests check both successful and rejected requests for sensitive-content exclusion and line injection. Fresh response dictionaries prevent cross-invocation mutation.

Use Python standard-library unittest with bytecode disabled. Tests require no external services, package downloads, AWS SDK, or cloud credentials. This work introduces no Terraform or CI configuration.

### D15 — M1-A acceptance and local commit

On December 1, 2026 the owner accepted the consolidated read-only review and authorized exactly one local commit of the nine reviewed M1-A files plus the status-only correction in `ARCHITECTURE.md`, with acceptance and evidence updates to README and detailed documentation. The accepted handler and tests remain unchanged; their SHA-256 hashes and the latest 19-test result are recorded in `testing.md`.

The architecture correction changes authorization wording only. It does not change system design or authorize M1-B, other milestones, AWS access, publishing, schedules, permissions, or installations. Keep owner-maintained `AGENTS.md` unchanged; its stale references to the existing implementation-plan and testing documents remain a nonblocking owner follow-up.
