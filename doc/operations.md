# CloudForge — offline source verification

## Current safe workflow (M1-B)

This is a resource-free skeleton and a static scanner fixture, not a deployable
service. From a clean checkout of the reviewed feature branch, use an
independently reviewed Python executable. No package installation or cloud
credentials are required for:

```text
python -B scripts/verify_source.py
python -B scripts/verify_dependency_artifacts.py --metadata-only
python -B -m unittest discover -s tests -p "test_*.py" -v
git diff --check
```

The source check returns 0 only for the reviewed M1 source inventory, version
files and token contracts; 1 on mismatch. It permits whitespace changes but
is not an HCL grammar parser or a general security scanner. It intentionally
rejects extra files in the two inspected directories; when a verified
dependency lock is generated later, update the reviewed inventory before
admitting the lock. Do not use this guard as authorization to run Terraform.

The Python and Terraform selection files reflect the previously approved
versions. Linux source-only checks have been performed with the existing
CPython 3.12.16; the Python 3.14.10 selection was not changed. Refer to the
verification record and dependency review for actual results and limitations.

## Offline dependency digest evidence

`doc/dependency-artifacts.json` captures the six official published ZIP digests
for the selected Terraform CLI, AWS provider and Archive provider, with exact
release URLs and an explicitly unsigned observation status.
`--metadata-only` tests the snapshot's schema and coordinates, not its origin or
the actual binary bytes. Exit 0 means that check succeeded.

For a future controlled, stable staging directory containing only the three
ZIPs for one platform and their three original `SHA256SUMS` text files, the
read-only helper can compare local bytes with the reviewed snapshot and local
manifest. Example (replace the directory placeholder):

```text
python -B scripts/verify_dependency_artifacts.py --artifact-dir <dedicated-directory> --platform linux_amd64
```

Use `windows_amd64` for the other naming set. Exact filenames are in the JSON
snapshot: for each selected component and version, its platform ZIP and
`<component>_<version>_SHA256SUMS`. Keep detached signature files and trusted
key material separately; verify authenticity of the original checksum manifests
with independently trusted signing keys and reviewed tools using
[HashiCorp's verification guidance](https://www.hashicorp.com/id/trust/security).
Do not extract, launch or lock any dependency until the separate signature,
advisory and execution gates are satisfied. This helper performs no signatures,
downloads, extraction or tool execution. It returns 0 for matching digests,
1 for rejected/unavailable input, 2 for invalid arguments. A digest match
against unsigned metadata is **not** permission to execute a binary or evidence
of a generated Terraform lock.

The input directory must be controlled and stable. The helper rejects known
links, nonregular files, malformed/duplicate checksum rows, incorrect coordinates,
unknown inventory and bounded-size violations; it is not a sandbox against
concurrent malicious filesystem changes or an authentication mechanism.
Only synthetic archive contents were tested, including both platform naming
sets on Linux. No release archive bytes or detached signatures were available.

## Deferred Terraform and scanner evidence

**Not executed in this increment.** Before any Terraform or Trivy tool is
run, review the exact binary and dependency versions, relevant advisories,
official signed checksum metadata and artifact integrity. Recheck the
HashiCorp CI incident disposition; no unverified binary installation or
automatic version substitution. The toolchain, lock generation and scanner
checks remain pending. See [decisions](decisions.md).

Once a verified, zero-cost, isolated environment and reviewed inputs are
available, M1-B calls for these stages (not a deployment):

1. Prepare verified provider mirrors and Windows/Linux amd64 lock entries
   from official distribution channels, with signature/checksum evidence.
   Do not fabricate or hand-write hashes into a dependency lock.
2. Stage only the five root Terraform files and verified lock into a fresh
   disposable directory with no backend, state, local overrides or
   credentials. Use independently verified networking isolation and a
   provider mirror with no direct download fallback, not an inherited
   global Terraform CLI configuration.
3. Run `terraform fmt -check -recursive` for source formatting; in the
   disposable **root-only** copy run
   `terraform init -backend=false -input=false -lockfile=readonly` and
   `terraform validate`. Neither command has been run here. Do not run
   plan, apply, destroy, test with provisioning, or AWS requests.
4. With a verified scanner and reviewed/fresh check bundle, statically scan
   the root and the fixture separately, using the planned severity gate:
   `trivy config --skip-check-update --exit-code 1 --severity HIGH,CRITICAL infra`
   and
   `trivy config --skip-check-update --exit-code 1 --severity HIGH,CRITICAL tests/fixtures/insecure-s3`.
   Keep the scanner isolated from external networking; check its exact
   version flags and configuration before running. An empty root scan is
   not evidence of secure deployed infrastructure. The intentionally
   insecure fixture must produce the expected finding (AWS-0086 or
   corresponding AVD ID) with exit 1; a scanner error alone does not pass.
   Retain all-severity counts, scanner/bundle version and sanitized excerpts.
5. Windows/Linux portable checks and any review-only CI definition remain
   pending. No workflow activation, execution, or deployment is authorized.

The fixture must never be initialized, planned, applied, deployed, or
included in root staging. Its impossible Terraform version constraint is
defense in depth, not permission to execute it.

## Recovery and publication boundary

If a source guard, provenance check, scanner, or tool fails, preserve the
actual result and stop that stage; fix only in-scope source or verification
code. Do not change host settings, weaken guard controls, or perform cloud
calls. Record the exact source commit and evidence; leave local work on the
feature branch if safe publication cannot be verified. No state, credentials,
plans, raw logs or generated packages belong in public commits.

AWS integration, owner-approved deployment and teardown procedures belong
to later milestones and are intentionally not executed or expanded here.
