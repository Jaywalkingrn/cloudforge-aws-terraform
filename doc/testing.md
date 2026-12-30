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

---

## SpawnReady redesign preflight — 2026-12-29

Read-only retrieval of `app/handler.py` and `tests/test_handler.py` from the
accepted main revision `baca41a87cd87ebe635e2ef9478f712f1959324c`. Materialized
only those two files into a temporary isolated directory; SHA-256 matched the
historical acceptance values recorded above:

| File | SHA-256 |
| --- | --- |
| app/handler.py | e0dfc274f3d3bd99a780ebaf9672941ee6624ccae7b737cebb0a799d5bf45cda |
| tests/test_handler.py | 3c5b65a48bb571cb2f802daec5108d4966a6556c0fec1a62bbb45b7be6c8d035 |

Command: `python -B -m unittest discover -s tests -p 'test_*.py' -v`.
Observed Linux Python 3.12.16: 19 test methods, 0.009 s, OK, native exit 0.
This verifies preserved legacy behavior under this environment only. No AWS
calls, new dependencies, Terraform commands, hosted CI, infrastructure tests
or SpawnReady feature implementations were performed. New product requirements
remain unverified. The historical CloudForge evidence above remains intact.

---

## SR-M1 manual development — 2026-12-30

Baseline: main `b060ac7e909bf7a68ce8d794ebb44a7f7c4e6512`.
All baseline file blobs were materialized from that exact revision and Git
blob hashes matched the remote tree. Existing handler and tests remain
byte-identical to accepted source hashes documented above. No AWS credentials,
SDK, API calls, Terraform, CI activation, cloud provisioning or paid resources.

### Tests actually executed

- Linux CPython 3.12.16. Initial preserved legacy suite: 19/19 passed.
- First integrated engine test: 34/35 methods passed; the deeply nested JSON
  rejection case failed. Added explicit depth bound, then 39/39 passed with
  API contract tests. Added cleanup/error/expiry regression tests: 42/42.
- Final credential-free full suite: 43 methods in 2.188 seconds, exit 0.
  Command: `python -B -m unittest discover -s tests -p 'test_*.py' -v`;
  run with stripped environment and EC2 metadata disabled. Subtests not
  counted separately. Includes 19 identical legacy methods and 24 new methods.
- Isolated CPython 3.12 venv without pip/system site packages: copied the
  exact 13 installed Linux runtime distributions after verifying **420**
  SHA-256 RECORD entries (zero mismatches in the required set). Full suite:
  43 methods in 2.135 seconds, exit 0. Actual local Uvicorn HTTP checks
  (GET health and POST blueprint validate) both returned HTTP 200; valid
  fingerprint, no external network/AWS. Test runner terminated process
  (return -15), not a graceful-shutdown claim. The disposable DB was not
  published. No client dependency was needed; httpx is not in the lock.
- Dependency candidates and exact wheel SHA-256 are in requirements.txt.
  PyPI exact release files reviewed; offline pip dry-run with hash/binary
  flags recognized the installed Linux versions. No wheel download, fresh
  hash-lock installation, independent attestation check, vulnerability scan,
  or Windows test occurred. An exploratory unrelated certifi RECORD check
  had one mismatch; certifi/httpx were excluded and not used by the final
  isolated test. Do not treat the above as a blanket security approval.

### Source-bound evidence

The following SHA-256 values bind the evidence to the implementation/test
files actually exercised and the dependency lock. Documentation edits do not
change the tested source.

| File | SHA-256 |
| --- | --- |
| app/api.py | d7224aa691993b30f7585a618047ff605084d0b1f6abb04133340388073bfc1b |
| app/blueprint.py | 21f96dc9da51540263e55df2fdb38800ae89b3e8caf3e6f473fa76e48d658895 |
| app/cli.py | 88545684fe8eeab8a1b3ddf2c15efe40b0b19583c4b8e922657203d55c892438 |
| app/engine.py | 54e80a09f42035b000619455a5771f2ffd2091852c05c49c4ccae2c7d7a749e9 |
| app/handler.py | e0dfc274f3d3bd99a780ebaf9672941ee6624ccae7b737cebb0a799d5bf45cda |
| app/server.py | 86158ca7c974ff8f7034a58d05945f60c467ace638a11c192dcbba9848622288 |
| app/simulation.py | 7e7b66f87f595d677d334a4f2ebe5c539176914d20dd85bc13b197ff5dd8e800 |
| doc/example-blueprint.json | fb5057774c66cc19abc4c6848c9f672ddcfe58cc445fcf66c1426b0d71d445ec |
| requirements-dev.txt | a8770b55223c5be1575bc004fa9d15e325437b64fd2e1e4ce75f31a5f3e660bd |
| requirements.txt | e0c3f7c31c262fd04654743b625c21bb28ee5ae7d749013b4838220cb2f45ca3 |
| tests/test_api.py | cd9cd304ae1f59b09e8e252a27ea5570595acb9e845b43dd9549cc0c8333c186 |
| tests/test_blueprint.py | 99ee7c462cdf4e6a8e1924873bbe5c775c592ae850503c8a0f52c1e00fd2a1b1 |
| tests/test_cli.py | 13fa689a460761e2a6cf32c1c142b385f58a3389c0fb886d99e55292e0d0cd45 |
| tests/test_engine.py | 199e4b8bb3b80315fc6fd19eb5fdbbf6b518a4628f952fa36a1059eb7dbd84f9 |
| tests/test_handler.py | 3c5b65a48bb571cb2f802daec5108d4966a6556c0fec1a62bbb45b7be6c8d035 |

### Acceptance status

Implementation is a review candidate, not an owner-accepted milestone.
Fresh isolated hash-locked wheel installation and dependency-security review
remain pending. No real provisioning, AWS network behavior, live cost,
teardown or automatic expiry claimed. Further milestones not authorized by
this evidence. The separately recorded five live/seven simulated AWS
authorization checks retain their owner-reported attribution.

---

## SR-M2 candidate — 2026-12-30

Merged SR-M1 baseline d81f449ffcd6854cc769cfcdf8ea8533ef2854f8, 27 verified remote blobs. Baseline 43/43 passed. New preflight, mock-only runner and static contract tests added. Final isolated credential-free environment test command `python -B -m unittest discover -s tests -p "test_*.py" -q`: 51 methods, OK, exit 0. Test counts are methods, not subtests. Demo command on the documented blueprint yielded synthetic USD 0.022192 with live authorization false. No Terraform executable was present, so no native Terraform commands were executed. Official version releases reviewed; signature/checksum verification and provider lock remain outstanding. The checked-in runner refuses unverified tooling and a regression test confirms no subprocess invocation. Static contract assertions are not Terraform verification. No AWS access, paid resources, state creation, or CI activation. Prior SR-M1 dependency-security verification remains pending.

A single oversized shell argument while preparing the new baseline exceeded the executor argument limit; corrected by comparing and copying the existing verified local blobs against all 27 current remote blob hashes. No repository changes were made by the failed materialization.

| Tested source/candidate module | SHA-256 |
| --- | --- |
| app/preflight.py | cd107bb11007855c04035c51eada5407e1eb1412d61eda2e2a3666eb404a12b5 |
| app/terraform_verify.py | 7b77a4acbf64682747343a7abdcd227f7dce996673736594b07aaf72d0dec6f8 |
| app/simulation.py | 0c6da46c9cfd4a56dbdfd26198a9d2875c4764d8f446c65bc8d249888586d93e |
| tests/test_preflight.py | 54d094cccd795409aaab05847fbcdcee071216e331b5ba3ed435f1be3fff9413 |
| tests/test_engine.py | d60d1e99d29ea39ed374f6a5eb6dcda256bfd53879958c8155275971101186d3 |
| infra/toolchain.json | 1e792d925c5e668d3f01a99ab977d63db6611087e2a68556bfaf4aa3d5ce05a2 |
| infra/workspace/main.tf | f9c1f7c6b48f3d25208e18624f591b110284fff39abd0b876626b4fe7ed15070 |
| infra/workspace/outputs.tf | 0348eae35025dd22a424decdbad0775c2d265b0c6c96d97e7386150f2fde2b5a |
| infra/workspace/tests/offline.tftest.hcl | ac057bbf5310ea165184a2c3c169591ab1c2394d2df08db88d6b49a181fe9b75 |
| infra/workspace/variables.tf | 9ab702088fd541250b4d7c6f527f4c82ddad9f203fa0d25c986f6b060cb28f5a |
| infra/workspace/versions.tf | a419aa950a99831af87ce4e044c2390c3fa43bc341130e47a4ecf86c9664e7e5 |

### SR-M2 / SR-M5 integration (2026-12-30)

Reconciled the SR-M2 candidate with owner-merged SR-M5 at main commit
ef9e839eb2e3d7298885fd4b9bb62d8fc05caf6e. Verified all 30 merged baseline
blobs and 37 SR-M2 draft blobs before combining. Resolved the overlapping
README and approval-register status edits without dropping either scope.
Ran the full combined credential-free unittest suite: 60/60 methods, OK,
exit 0, including all nine SR-M5 sharing checks and eight SR-M2 additions.
No native Terraform or live AWS operations were executed. All earlier
toolchain gates remain blocking.

### SR-M2 native CI verification — 2026-12-30

Run [52737934293](https://github.com/Jaywalkingrn/spawnready/actions/runs/52737934293) independently verified signed Terraform 1.17.2 and AWS provider 6.75.0 archives against HashiCorp's published full signing-key fingerprint, verified their SHA-256 checksums, and generated the Linux x86-64 provider lock inside a kernel network namespace. The formatted HCL output matched the original candidate byte-for-byte. Candidate outputs were read from the job log and verified before pinning the lock/manifest. Run [52738394767](https://github.com/Jaywalkingrn/spawnready/actions/runs/52738394767), head `822b1b3f72d153257660576680c501c8b8faa5bd`, completed successfully: fresh Linux Python 3.12 hash-locked install and 61/61 backend tests (including the new network isolation rejection test), all four native commands exit 0 (`fmt`, `init`, `validate`, `test`), and 3/3 native Terraform **mock-plan** tests. The worker's environment contained no AWS credentials and the Terraform execution happened with no non-loopback network interfaces. The tested module is still mock-only; no live plan, apply, destroy, AWS authorization expansion, costs or new live AWS results. Windows and comprehensive Python dependency vulnerability review remain pending. Standard GitHub runner, no cache/artifact upload.
