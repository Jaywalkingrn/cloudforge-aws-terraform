# SR-M2 — Offline Terraform and policy preflight (review candidate)

**Status:** Python policy/preflight and candidate infrastructure source implemented; signed Terraform and provider archives, Linux provider lock and native mock verification passed on credential-free GitHub Actions. No live infrastructure or real Terraform plan, apply or destroy occurred.

## Candidate logical topology

```mermaid
flowchart LR
  B[Canonical blueprint] --> C[Validated module inputs]
  C --> P[Policy and cost preflight]
  P --> |Source + input + price fingerprint| R[Offline preview]
  P --> |Unknown price / all live operations| D[Denied]
  C --> M[Reviewed candidate Terraform module]
  subgraph V[Proposed isolated VPC]
    A[Private application node]
    S[Private service node]
    A -->|Paired SG references, TCP 8080| S
  end
  M -. verified mock plan only .-> V
```

The module proposes one VPC (10.42.0.0/24), one private subnet
(10.42.0.0/26), an explicit local-only route table, one security group per
node, paired directional SG-reference egress/ingress rules, and up to four
t3.micro nodes with encrypted 8 GB gp3 root volumes, no public IP and required
IMDSv2. No internet gateway, NAT, endpoint, SSH, IAM instance profile, user-data,
or AMI lookup. The AMI sentinel is intentionally not deployable. A sentinel
is not a cloud safety guarantee: **never run normal Terraform plan, apply, or
destroy on this candidate; even a failed apply could create partial resources.**
The module does not install a test listener or provide Systems Manager.
Live topology, service behavior, AMI provenance, ownership, access, price and
teardown remain SR-M3 concerns. Tags identify intent, never prove ownership.

The candidate AWS provider documents removal of default VPC security group
egress upon creation; separately declared referenced-group rules express only
the intended directional edges. Real effective rules and stateful response
traffic have not been tested. See exact provider version documentation:
[security group](https://github.com/hashicorp/terraform-provider-aws/blob/v6.75.0/website/docs/r/security_group.html.markdown),
[ingress rule](https://github.com/hashicorp/terraform-provider-aws/blob/v6.75.0/website/docs/r/vpc_security_group_ingress_rule.html.markdown),
[egress rule](https://github.com/hashicorp/terraform-provider-aws/blob/v6.75.0/website/docs/r/vpc_security_group_egress_rule.html.markdown),
[instance](https://github.com/hashicorp/terraform-provider-aws/blob/v6.75.0/website/docs/r/instance.html.markdown).

## Preview and fail-closed cost semantics

```bash
python -B -m app.preflight doc/example-blueprint.json \
  --workspace-id 3a6ceeca-bc21-4aa2-9f90-5c4f235c1b1f
```

The output binds canonical blueprint, workspace UUID, content hashes of the
fixed module files, resource intent, input values and pricing snapshot. It is
not a Terraform plan hash or approval. No arbitrary HCL is generated and no
user-provided source is executed. The engine's simulated plan records this
preview. With no trusted pricing the result denies on unknown price.

`--demo-prices` switches to deliberately synthetic rates of USD 0.01 per
node-hour and USD 0.10 per GB-month, **not** AWS prices. The two-node one-hour
example yields USD 0.022192, rounded upward to six decimals. Cost is compute
plus prorated 8 GB root storage per node over a chosen 730-hour month.
Actual AWS billing granularity, AMI charges, taxes, data transfer, snapshots,
regional differences and account credit eligibility are unverified. Any demo
quote exceeding the illustrative USD 1 limit is denied; every result has
`live_authorized: false` regardless of fixture math. The USD limit is not
spending approval; authorized incremental budget remains CAD $0.

## Verification runner and toolchain hold

Pinned candidates: [Terraform 1.17.2](https://releases.hashicorp.com/terraform/1.17.2/)
and [AWS provider 6.75.0](https://releases.hashicorp.com/terraform-provider-aws/6.75.0/).
The initial candidate was blocked by missing tools. A separately authorized standard GitHub Actions runner fetched both signed checksum files and archives, verified the published full signing key fingerprint and SHA-256 checksums, generated the Linux provider lock without network access, and pinned the extracted binary, provider zip and lock hashes in `infra/toolchain.json`. The runner refuses missing/mismatched digests or network interfaces beyond loopback.

To reproduce the verified checks, use a
network-disabled environment with no AWS credentials, a signed-checksum
verified Linux amd64 Terraform binary and provider archive, and a reviewed
provider lockfile. The runner has a fixed allowlist: fmt check, backend-free
init with readonly lock and filesystem mirror only, validate, and one
mock-provider **plan-only** test file. It stages the exact module files and
verified artifacts into a private temporary directory, strips inherited
credentials/config, sets a fixed CLI config, does not use a shell, uses
bounded timeouts, and reports command-level results without publishing raw
state or logs. The checked-in manifest and lock bind the verified artifacts; execution requires network isolation. The CI script downloads and verifies official archives before invoking the fixed commands in a separate network namespace. See HashiCorp's
[provider mocking guide](https://developer.hashicorp.com/terraform/language/tests/mocking).

## Actual verification and remaining work

The Python tests exercise fixture cost arithmetic, unknown-price denial,
fingerprint changes, invalid/forged input, static source contract and
unverified runner refusal. Static assertions are not an HCL parser, provider
schema validation or native Terraform test. Native formatting, backend-free readonly init, validation and mock-plan tests all exited zero; 3/3 native plan-only mock tests passed, including two negative cases. The combined backend suite passed 61/61 after a fresh Linux hash-locked Python install. See [run 52738394767](https://github.com/Jaywalkingrn/spawnready/actions/runs/52738394767). No real state or plan files were published. SR-M3, live deployment, real IAM changes and spend remain gated.
