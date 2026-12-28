# CloudForge — Verification Evidence

**Status:** Historical M0 evidence and local M1-A verification; M1-A owner-accepted December 1, 2026. No deployment results exist.
**M0 record date:** November 25, 2026, America/Toronto. Later session evidence is timestamped separately below.

### Evidence attribution

Owner statements are labeled owner-provided. Agent observations identify commands and actual results. Version checks establish executable availability, not artifact integrity or comprehensive security suitability.

### M0 — Owner-provided evidence

The owner reported installation and integrity verification completed on **November 25, 2026**:

| Component | Owner-reported result |
|---|---|
| Python 3.14.10 | Matching SHA-256; valid Python Software Foundation Authenticode signature |
| Terraform 1.17.2 | Matching SHA-256; valid HashiCorp Authenticode signature |
| PowerShell 7.7.0 | WinGet installer checksum verification |
| Cosign 3.1.5 | WinGet installer checksum verification |
| Trivy 0.76.2 | Matching SHA-256; successful Cosign verification using official release workflow identity |
| Git | Upgraded to 2.56.1.windows.1; existing author identity preserved |
| Python 3.11.9 | Preserved |

The agent did not repeat these integrity checks or independently verify author-identity preservation. No Git-upgrade integrity method beyond the owner’s supplied statement is asserted.

### M0 — Independently observed runtime results

Working directory:

```text
%USERPROFILE%\Projects\cloudforge-aws-terraform
```

#### Current Git audit

Commands:

```powershell
Get-Command git,pwsh -All
git --version
pwsh --version
git status --short
```

| Check | Result | Native exit |
|---|---|---|
| Git location | `C:\Program Files\Git\cmd\git.exe` | Not applicable |
| Git version | `2.56.1.windows.1` | 0 |
| PowerShell version | Bundled `7.6.9` | 0 |
| Working tree | `git status --short`: no output | 0 |

Git 2.45.1.windows.1 was observed in an earlier audit. It is historical evidence, superseded by the current runtime result.

A standard `C:\Program Files\PowerShell\7\pwsh.exe` executable was not found. Earlier invocation of the user’s WindowsApps PowerShell alias failed. The owner’s 7.7.0 installation remains owner-verified; it has not been independently executed from the agent.

#### Verified tool selection and process-local PATH test

| Tool | Independently verified executable |
|---|---|
| Python | `%USERPROFILE%\AppData\Local\Programs\Python\Python314\python.exe` |
| Terraform | `%USERPROFILE%\Tools\Terraform\1.17.2\terraform.exe` |
| Trivy | `%USERPROFILE%\Tools\Trivy\0.76.2\trivy.exe` |
| Cosign | `%USERPROFILE%\AppData\Local\Microsoft\WinGet\Packages\Sigstore.Cosign_Microsoft.Winget.Source_8wekyb3d8bbwe\cosign-windows-amd64.exe` |

A prior audit on November 25 temporarily set process PATH to only these verified tool directories, resolved each application, compared its absolute location, and ran:

| Command | Observed output | Native exit |
|---|---|---|
| `python --version` | Python 3.14.10 | 0 |
| `terraform version` | Terraform 1.17.2, windows_amd64 | 0 |
| `trivy --version` | Version 0.76.2 | 0 |
| `cosign-windows-amd64 version` | v3.1.5, windows/amd64 | 0 |

All paths matched. Original process PATH restoration was confirmed.

The initial harness had a PowerShell parameter error; it was corrected before the complete successful rerun.

Default process PATH differs from stored user PATH. Absolute-path selection is the accepted strategy; no global PATH repair is required.

User-specific path prefixes have been redacted to %USERPROFILE%. These paths are audit evidence, not tracked verification-script defaults.

### Security review status

See `decisions.md`:

- Git November 10 advisories: disposition recorded against observed 2.56.1.
- PowerShell CVE-2026-122985: bundled 7.6.9 remains affected; prefer owner 7.7.0.
- Python, Terraform, Trivy, Cosign, provider, and CI dependency reviews remain pending where no documented review exists.
- Provider checksum and action-SHA verification must precede dependency execution during M1.

No blanket “security review passed” claim is made.

### Historical M0 closeout (before M1-A)

No application tests, Terraform validation/mock tests, package reproducibility checks, infrastructure scans, CI runs, AWS calls, deployment, or cleanup verification have occurred.

Future entries must record actual date, environment, tool versions, command, native exit, test count where applicable, outcome, sanitized evidence, and limitations. Failed checks remain recorded with their resolution.

M1–M4 remain unapproved. This record contains M0 evidence only.

The paragraph above records the M0 state at the time; it is superseded for M1-A only by the owner's later authorization and the evidence below. M1-B and M2–M4 remain unapproved.

### Interactive and scheduled runtime audits

- Interactive setup in this conversation verified the correct local checkout, clean branch `codex/m1-offline-foundation`, `workspace-write`, `on-request`, approval reviewer `user`, and restricted network. The active session record was the authority; the global config's `read-only` sandbox default was not the effective conversation setting. No write or network probes were used.
- The five-minute scheduled verification supplied trigger time `2026-11-26T04:36:44.265Z`; its active turn record was `2026-11-26T04:36:44.412Z`. It continued this same conversation in the existing checkout, confirmed the same policy and clean branch, and made no project changes or AWS calls. This establishes a successful scheduled runtime check, not a guarantee of future runs or exact scheduling latency. The owner subsequently confirmed success and restored the permanent weekend schedule.
- The current development trigger supplied `2026-11-28T20:12:32.788Z`, with turn context `2026-11-28T20:12:33.230Z`. The nominal schedule remains 10 AM America/Toronto; the supplied trigger is later than that time. No claim that this session started at 10 AM is made.
- Current preflight confirmed the existing checkout, clean branch `codex/m1-offline-foundation`, active `workspace-write`, `on-request`, reviewer `user`, and `network_access: false` with restricted networking. Protected `.git`, `.agents`, `.codex`, and `.aws` paths remain read-only. No permissions were altered or probed with writes/network requests.
- The owner accepted M0 and explicitly authorized M1-A for scheduled sessions. The authorization was recorded in `implementation-plan.md` before application code was created. This overrides older blanket M1-unapproved wording only for the named subset.

### M1-A — Application Foundation verification

This session added the local handler and standard-library tests. The initial repository had no application or test files and no previous implementation awaiting review.

Tool discovery/version commands and results:

| Check | Actual observation | Exit |
| --- | --- | --- |
| PowerShell preflight (`$PSVersionTable.PSVersion`, process path) | Bundled 7.6.9; affected by the already documented XML advisory | 0 |
| `Get-Command pwsh,git -All` and explicit `Get-Item` discovery | Found system/bundled Git, bundled PowerShell, zero-length WindowsApps alias, and Python executable; standard Program Files PowerShell path absent | 1 for the combined discovery command because a requested path was absent |
| Explicit Python `-I -B -c "import sys; print(sys.executable); print(sys.version)"` | Python 3.14.10 at the previously documented Python314 path | 0 |
| Explicit system Git `--version` | 2.56.1.windows.1 | 0 |

Subsequent Python and Git verification used `C:\Windows\System32\cmd.exe` explicitly. Python executable: `%USERPROFILE%\AppData\Local\Programs\Python\Python314\python.exe`. Git executable: `C:\Program Files\Git\cmd\git.exe`. The user-profile prefix is redacted consistently with earlier evidence. Version execution establishes availability; it does not independently repeat installer integrity checks.

Actual unit-test command, from the repository root (using that verified absolute Python path):

```text
"%USERPROFILE%\AppData\Local\Programs\Python\Python314\python.exe" -B -m unittest discover -s tests -p "test_*.py" -v
```

Result: **19 test methods, exit 0, OK**. The runner reported `Ran 19 tests in 0.004s`; parameterized subtests are not counted as additional methods. No test failures occurred. Bytecode generation was disabled.

Coverage includes health/404 JSON response contracts, wrong methods, exact paths, unsupported/missing versions, malformed/missing fields, query independence, request-ID validation and spoofing, one JSON line per invocation, allowlisted log fields, sensitive-content exclusion on success/rejection, input immutability, and response isolation across invocations.

Security evidence and limited offline-use disposition are in D13 of `decisions.md`. Online source retrieval used the web tool, not shell networking or changed sandbox settings. No application dependencies were installed and no AWS API, cloud credentials, Terraform, scanner, or CI job was used.

Hygiene verification commands used the explicit system Git and Python paths above:

```text
"C:\Program Files\Git\cmd\git.exe" --no-optional-locks diff --check
```

The first diff check exited 0 but warned that `.gitignore` CRLF would be replaced by LF. A separate byte-level Python check of the nine changed/new text files found no trailing whitespace, but found CRLF in `.gitignore` and exited 1. That file was normalized to LF. The check compares every line with its right-stripped form and searches raw bytes for CRLF, including untracked files that Git's diff check omits. No implementation tests were rerun for documentation/line-ending-only changes.

The byte-level check was executed through the verified Python executable with `-I -B -c` and these statements (line breaks shown for readability):

```python
from pathlib import Path
files = [Path(p) for p in (
    '.gitattributes', '.gitignore', 'README.md', 'app/handler.py',
    'tests/test_handler.py', 'doc/spec.md', 'doc/implementation-plan.md',
    'doc/decisions.md', 'doc/testing.md',
)]
bad = [str(p) + ':' + str(i) for p in files
       for i, line in enumerate(p.read_bytes().splitlines(), 1)
       if line.rstrip() != line]
crlf = [str(p) for p in files if b'\r\n' in p.read_bytes()]
print('Trailing-whitespace findings:', bad)
print('CRLF files:', crlf)
raise SystemExit(bool(bad or crlf))
```

After normalization, both the byte-level check and `git --no-optional-locks diff --check` exited **0**; there were no whitespace/CRLF findings or Git warnings. The actual handler and tracked diffs were reviewed. Final status showed six modified tracked files and the three new files `.gitattributes`, `app/handler.py`, and `tests/test_handler.py`, all unstaged. No commit or publishing operation was performed.

Limitations: Windows-only local verification. No AWS routing, Lambda packaging/runtime, cloud log ingestion, Linux execution, CI, infrastructure validation, deployment, or cleanup verification is claimed. Tests exercise local JSON events, not a live service. Future sessions must stop while these changes await owner review.

### M1-A acceptance review and owner acceptance — December 1, 2026

The consolidated read-only review inspected all nine changed/new M1-A files against the recorded application scope. It found no blocking implementation defect or unauthorized infrastructure change. Responses, rejection handling, routing strictness, allowlisted structured logs, sensitive-input exclusion, input immutability, and invocation isolation match the local contract. No Terraform, provider, CI, packaging, state, or deployment files were introduced.

Because the historical test record did not bind its result to source hashes, the acceptance review reran the documented unittest command once using the verified Python 3.14.10 executable with `-B`. Actual result: **19 test methods, 0.003 seconds, OK, exit 0**. Subtests are not counted as additional methods. The Git whitespace check and a separate whitespace/LF check covering all nine files each exited **0**, with no findings. All 13 sampled source, documentation, governance, configuration, and rule hashes were unchanged by the review; nothing was staged.

Accepted source SHA-256 hashes:

| File | SHA-256 |
| --- | --- |
| `app/handler.py` | `E0DFC274F3D3BD99A780EBAF9672941EE6624CCAE7B737CEBB0A799D5BF45CDA` |
| `tests/test_handler.py` | `3C5B65A48BB571CB2F802DAEC5108D4966A6556C0FEC1A62BBB45B7BE6C8D035` |

VibeDoctor returned `no_projects`; its additional static check was unavailable and no project was added. The review did not independently refresh historical security dispositions. These limitations do not turn the local application result into AWS or production verification.

The owner subsequently accepted M1-A and authorized one local commit of the nine reviewed files plus the documentation-only authorization-status correction in `ARCHITECTURE.md`, with acceptance/evidence updates in README and detailed documentation. Before those documentation updates, the handler and tests matched the accepted hashes above. They were left unchanged, so the 19 tests were not rerun for this documentation-only closeout. M1-B and later milestones remain unapproved.

Nonblocking owner follow-up: `AGENTS.md` still labels the existing implementation-plan and testing documents as not yet created. It remains unchanged. All AWS, packaging/runtime, cloud logging, Linux, CI, infrastructure, and security-review limitations above remain in force.

### M1-B — Offline skeleton and source verification (December 26, 2026)

**Scope:** PE-20261222-01, bounded offline M1-B only. No provisioning,
deployment, CI execution, provider loading or paid resource creation. CAD $0
incremental spend.

**Baseline and revision.** Authenticated repository metadata matched the
authorized public CloudForge repository. Current default branch main was
`baca41a87cd87ebe635e2ef9478f712f1959324c`, tree
`af3a8d53654aeaf4a162e951d3bd63f459cc660f`. The historical branch
`codex/m1-offline-foundation` at `a87be648271d4506ae4db9ce07cb2da35e096a41`
had the same source tree; PR #1 was merged by squash. Zero open PRs/issues
were returned. Retrieved all 12 baseline Git blobs, independently checked
their Git hashes, confirmed the tree and reconstructed the signed commit
object matching the reported SHA. No overlapping in-progress remote source
was observed. The grant and current branch state were rechecked before
finalizing; unchanged.

Local feature branch: `codex/m1b-offline-skeleton-20261226`.
The authorization-plan-only local commit
`8f2ecc2ef41124eea5ae2d26da1e2e52a4d622fb` preceded source work.
Tested source commit: `3c6c20d62bd99c26ca634811b028c5be56c7491f`; tree
`1b7ca882288f54a94b6783c7f5ec34e0c46e30e6`. This evidence is a subsequent
documentation-only local change, not a remote PR or acceptance.

**Environment:** existing isolated scratch workspace, Linux x86_64, Git
2.56.1 and CPython 3.12.16. No installations, host configuration changes,
credentials, real AWS calls, image pulls or CI jobs. Source checks used
repository-owned data and Python standard library; no external network
operation is in those checks. Host-level network namespace isolation was
not established and no provider/scanner execution was attempted.

| Actual command / check | Observed result | Exit |
| --- | --- | ---: |
| `git worktree add --detach <verification-dir> 3c6c20d62bd99c26ca634811b028c5be56c7491f`; `git rev-parse HEAD`; `git status --short` | Exact revision, clean detached worktree | 0 |
| `python -B scripts/verify_source.py` | **10/10** source checks: 2 inventories, 5 root files, 1 isolated fixture, 2 version files | 0 |
| `python -B -m unittest discover -s tests -p "test_*.py" -v` | **42/42** passed; 19 accepted handler methods + 23 new source-contract test methods, 0 failures/errors/skips; 0.060 seconds on clean worktree. Initial development suite 38/38, extended suite 42/42. | 0 |
| `python -B -` AST parsing and import-root audit, using `sys.stdlib_module_names` plus local `app` and `scripts` | 4 Python files, 14 distinct import roots, no third-party imports | 0 |
| `python -B -` byte LF/trailing-whitespace and SHA-256 checks | 17 changed files with no CR/trailing whitespace; both M1-A accepted hashes unchanged | 0 |
| `git check-ignore infra/terraform.tfstate infra/deploy.tfplan infra/plan.json infra/deploy.tfplan.json infra/backend.local.hcl .aws/credentials app/package.zip private.pem` | All 8 sample artifact paths ignored; no actual secrets/artifacts created | 0 |
| `git check-ignore infra/.terraform.lock.hcl` | Lock not ignored (expected exit 1) | 1 |
| `git diff --quiet baca41a87cd87ebe635e2ef9478f712f1959324c HEAD -- AGENTS.md ARCHITECTURE.md app/handler.py tests/test_handler.py` | No diff to owner instructions, architecture or accepted app/tests | 0 |
| `git diff --check baca41a87cd87ebe635e2ef9478f712f1959324c HEAD` | No findings | 0 |
| `command -v terraform`, `command -v trivy`, `command -v cosign`, `command -v pwsh` | Each absent from PATH; no verified executable available | 1 each |

The 23 new tests assert source invariants and adversarial rejection of
unexpected/missing source, JSON overrides, nested modules, resource/data
blocks, backend, dynamic expression, provider version/source, environment
allowlist changes, altered fixture safety and control values, scan-ignore
injection, extra fixture files, mismatched version file, oversized and
non-UTF-8/CRLF files, linked source directory, CLI failure and sanitized
diagnostic. Whitespace-only formatting is accepted. These are source checks,
not Terraform expression evaluation, provider schema validation, or
misconfiguration detection by Trivy. Actual root resource count is zero;
the two intentionally insecure fixture resource blocks are outside the root.
No fixture execution or finding is claimed.

**Dependency evidence.** D16 records official published SHA-256 values for six
Windows/Linux amd64 ZIP files and current upstream advisory/release research,
including HCSEC-2026-64 and Go security updates. The checksums are source
metadata only: signatures, binaries, provider locks and full transitive
security disposition remain unverified. No dependency was installed or
executed; no lock was fabricated. The source pins are the historical
selected versions, not an assertion that those versions are cleared for use.
No Python 3.14.10 or Windows execution took place here.

**Review and publication.** Separately inspected actual staged diff against
the specification/implementation plan and the unchanged owner instructions.
Reviewed root declarations, exact pins, input constraints, local outputs,
fixture isolation and its impossible version guard, source-check fail-closed
behavior and limitations, test fixtures, file hygiene, and sanitized
documentation. No resources/backend/data/module in the root, no workflow
file, no M2 wiring, no private context, state, secret, or deployment artifacts
introduced. The source check is intentionally restrictive, requiring a reviewed
contract revision for later lock/source additions; it cannot establish HCL
syntax or schema correctness.

Both remote branch trees contained no `.github/workflows` definitions;
Actions runs query returned zero. Main protection reported disabled, rulesets
query empty, baseline check-runs/status counts zero. The connector rejected
workflow inventory and repository hooks endpoint queries, so external
trigger/cost safety could not be fully established. No remote ref, PR or merge
was created; retain the local branch and a verified baseline-to-head patch.
No external review or owner acceptance of this increment is claimed.

**Remaining M1-B:** independently verify executable, release integrity,
advisory/dependency and scanner bundle status; produce a real signed-checksum
provider lock and mirror proof; run actual Terraform formatting/validation and
Trivy root/fixture checks using zero-cost isolated verified tooling. Additional
PowerShell/portable checks, Windows evidence and review-only CI draft remain
pending; workflow activation/dispatch remains prohibited. M1-B is not
complete and no skill demonstration or deployment result is inferred.

## 2026-12-27 — M1-B dependency evidence increment (local, not published)

Scope: PE-20261222-01, offline M1-B only. Baseline remote main:
`baca41a87cd87ebe635e2ef9478f712f1959324c`. Recovered local M1-B source/evidence
revision `216bbdf6f75daedd5d2273b9757f67f641e0a3b9` and matched its full
baseline diff SHA-256 to the prior recovery patch. Rechecked the remote baseline,
both remote branches, open PRs and outstanding issues; no new competing changes
found. Before code, bounded the dependency evidence work in the implementation
plan (local commit `41bc21b7ce428a9b72c2dd0e350516c5f4427036`).

Tested source revision: `e5008861269c246c29a3f1d85df78a135549ecc3`,
tree `3547b2958f3883407c24ca132b3dbd35820e166d`, on local branch
`codex/m1b-offline-skeleton-20261226`. Clean detached verification worktree,
CPython 3.12.16, Git 2.56.1, Linux disposable cloud workspace. No dependencies
installed, no system settings changed, no cloud credentials, AWS calls,
deployment, CI or incremental spend.

| Actual command/check | Result | Exit |
| --- | --- | ---: |
| Recovered source: `python -B scripts/verify_source.py` | 10/10 passed | 0 |
| Recovered source: `python -B -m unittest discover -s tests -p 'test_*.py' -q` | 42/42 passed | 0 |
| `git worktree add --detach <verification-dir> HEAD`; `git rev-parse HEAD`; `git status --short` | Exact tested commit, clean checkout | 0 |
| `python -B scripts/verify_source.py` | 10/10 source-contract checks | 0 |
| `python -B scripts/verify_dependency_artifacts.py --metadata-only` | 6 reviewed coordinates; 0 archive bytes checked, no signature or execution approval | 0 |
| `python -B -m unittest discover -s tests -p 'test_*.py' -q` | 74/74 passed (19 handler, 23 source contract, 32 added dependency tests); no failures/errors/skips; 0.069 s | 0 |
| `python -B scripts/verify_dependency_artifacts.py --artifact-dir <empty-temp-dir> --platform linux_amd64` (subprocess in temporary directory) | Rejected missing/unexpected inventory; sanitized diagnostic | 1 (expected) |
| `python -B -` stdlib AST/import and D16 digest comparison audit | 6 Python files, 18 import roots, no third-party imports; 6/6 snapshot digests occur in D16 | 0 |
| `git diff --quiet 216bbdf6f75daedd5d2273b9757f67f641e0a3b9 HEAD -- AGENTS.md ARCHITECTURE.md app/handler.py tests/test_handler.py infra tests/fixtures scripts/verify_source.py tests/test_verify_source.py` | Unchanged prior code, owner instructions, skeleton, fixture and tests | 0 |
| `git diff --check baca41a87cd87ebe635e2ef9478f712f1959324c HEAD`; `git ls-tree -r --name-only HEAD` | No diff whitespace findings; inspected all 26 paths, no workflow files | 0 |
| `command -v terraform`, `command -v trivy`, `command -v cosign`, `command -v pwsh` | Absent from PATH | 1 each |
| `command -v gpg` | Present on PATH only; executable, keys and signatures not verified or invoked | 0 |

The new tests use synthetic byte strings, not actual released artifacts,
and cover strict metadata, both platform naming sets, missing/extra inputs,
traversal, wrong origin/version/hash, malformed or duplicate manifest rows,
tampering, size/link guards, and sanitized CLI outcomes. The six official
checksum values were revisited on December 27 and matched D16. This is
metadata research, not cryptographic signature verification, a generated lock,
an advisory clearance, or verified Windows runtime evidence. No archive
downloads or provider execution. No Terraform/Trivy checks ran.

Separate diff inspection checked the actual staged code and docs against
the spec and approved M1-B plan: exact origin/version/coordinate matching,
read-only streaming digests, restrictive input inventory, negative cases,
no third-party dependencies and explicit unsigned status. Input directories
must be controlled and stable; the checker is not a full filesystem sandbox,
HCL parser, or signer authentication tool. No owner instruction edits,
unrelated milestone, public-private information crossover, workflow, state,
credentials or deployment artifacts introduced. No external reviewer or owner
acceptance is claimed.

Publication recheck: main and historical branch complete recursive Git trees
contain no workflow definitions, and the target branch does not exist
remotely. Open PRs: 0; Actions run history: 0; rulesets: 0; main unprotected;
baseline check-runs and commit status entries: 0. The combined status is
pending with zero entries, not a passing CI result. Workflow collection
and repository hooks reads returned connector HTTP 400; this is not proof
of absence of integrations. External trigger and cost safety remain
unverified; no push, PR (including draft), merge or workflow activation.
Retain a verified local recovery patch. M1-B remains incomplete.

Next: if authorized and safely available, complete independently verified
toolchain/signature and advisory evidence, provider mirror/lock proof, actual
Terraform checks and Trivy root plus fixture detection; extend portable checks
and review-only CI text without activating workflows.
