# SpawnReady — AWS Environment and Local Agent Guidance

**Recorded:** 2026-12-29. **Scope:** Owner-supervised Windows developer setup
and restricted inspection only. This document neither implements a product
milestone nor authorizes deployment, teardown, spending, or autonomous AWS
access. The repository's [governance](../AGENTS.md),
[specification](spec.md) and [milestone gates](implementation-plan.md) prevail.

## Selected environment

| Item | Observed configuration |
| --- | --- |
| AWS experience | New AWS experience (project-based) |
| Project Region | `us-east-2` (Ohio) |
| AWS Agent Toolkit endpoint Region | `us-east-1` (N. Virginia), not a deployment Region |
| Local tools | Windows AWS CLI 2.44.9; uv 0.14.0; local Codex |
| Local AWS skills | 26 default skills installed |
| Owner profile | `spawnready`; temporary session for AWS-managed `AccountFullAccessRole` |
| Inspection profile | `spawnready-inspect`; custom `SpawnReadyInspectRole` under `/spawnready/` |
| Agent connection | AWS MCP proxy restricted to `spawnready-inspect` |
| Credit eligibility and balance | Student verification unresolved; actual credit balance and plan not verified here |

The earlier `ca-central-1` candidate in the architecture is a design candidate,
not the selected Region of this AWS project. Use Ohio for any separately
approved regional operation in this project; reconcile the proposed blueprint
and Terraform Region constraints during SR-M2/SR-M3 review. No changes to the
architecture or milestone authorization register are made by this note.

## Identity model and least privilege

Keep the AWS-managed owner role intact. The inspection role has a separate
trust policy naming only the existing administrator role, a maximum session
duration of 3,600 seconds, and one inline permissions policy named
`SpawnReadyInspectionOnly`. The inspection profile assumes the role using
the authenticated owner profile as its source. No permanent access keys were
created in this setup.

The policy allows exactly these EC2 metadata operations in `us-east-2`:

- `DescribeInstances`, `DescribeInstanceStatus`, `DescribeVpcs`, `DescribeSubnets`
- `DescribeRouteTables`, `DescribeSecurityGroups`, `DescribeNetworkAcls`
- `DescribeNetworkInterfaces`, `DescribeInternetGateways`, `DescribeNatGateways`
- `DescribeVpcEndpoints`, `DescribeAvailabilityZones`, `DescribeVolumes`

`sts:GetCallerIdentity` is permitted for identity verification. A separate
explicit deny covers actions outside this allowlist, including IAM changes,
resource mutation, role assumption and secret reads. Another deny covers the
allowed EC2 actions when the requested Region is not Ohio. EC2 metadata
actions without resource-level authorization use `Resource: "*"`; this makes
the inspection account-wide within the selected Region, not workspace-scoped.
Do not expose internal identifiers or sensitive tags in public evidence.

### Local MCP boundary

On Windows, Codex's local user configuration was backed up and given one
`aws-mcp` server using the official MCP proxy via `uvx`. The server points to
`https://aws-mcp.us-east-1.api.aws/mcp`. The named-profile environment setting
is `AWS_MCP_PROXY_PROFILES = "spawnready-inspect"`. Do not add the owner profile
to that list or fall back to other profiles. Review any proxy or skill update
before using it for live work. The initial proxy command uses the vendor's
`mcp-proxy-for-aws-cli@latest` entry; it is not a pinned product dependency.

An MCP profile is not an operating-system sandbox. Because both profiles
are available to the same Windows user, an agent with general shell access
could potentially invoke the owner profile outside MCP. Restrict local
inspection to MCP-only calls with manual owner review, do not approve
alternate credentials or shell-based AWS access, and use stronger process
and credential isolation before any unattended or untrusted execution.
The cloud-hosted Portfolio Builder has no authorization to access AWS
credentials, this MCP server or the live AWS project. Do not copy local
credentials into a cloud worker, GitHub, project files, or chat.

## Sanitized setup verification

Evidence below is transcribed from owner-provided PowerShell output and
local Codex result reports/screenshots on 2026-12-29. The documentation editor
did not independently rerun these AWS calls. The numbered matrix covers 12
authorization and identity checks (five live, seven simulated).

| ID | Verification method | Expected | Owner-reported result |
| --- | --- | --- | --- |
| 1 | CLI: EC2 DescribeVpcs, Ohio | Allowed | Allowed; count 1 |
| 2 | CLI: IAM ListRoles | Explicitly denied | AccessDenied |
| 3 | CLI: EC2 DescribeVpcs, N. Virginia | Explicitly denied | UnauthorizedOperation |
| 4 | IAM simulator: EC2 DescribeInstances, Ohio | Allowed | allowed |
| 5 | IAM simulator: EC2 RunInstances | Denied | explicitDeny |
| 6 | IAM simulator: EC2 TerminateInstances | Denied | explicitDeny |
| 7 | IAM simulator: EC2 AuthorizeSecurityGroupIngress | Denied | explicitDeny |
| 8 | IAM simulator: IAM PassRole | Denied | explicitDeny |
| 9 | IAM simulator: STS AssumeRole | Denied | explicitDeny |
| 10 | IAM simulator: Secrets Manager GetSecretValue | Denied | explicitDeny |
| 11 | MCP: STS GetCallerIdentity matches inspection role | True | True |
| 12 | MCP: IAM ListRoles | Denied | AccessDenied |

**Result: 12/12 reported checks matched expectations.** In addition, the
local Codex `aws___run_script` tool reported one VPC via EC2 DescribeVpcs,
matching the earlier CLI count. Both CLI profiles passed role identity
verification. These are setup and policy-control checks, not tests of
SpawnReady's application, Terraform, network topology, or deployment. The
simulator did not perform any of the simulated mutations. No billable
infrastructure was provisioned during this setup; account billing has not
been independently audited. Do not infer actual costs or available credits
from these results. No account IDs, session identifiers, authorization URLs,
credentials or raw logs are included.

## Project operating guidance (high-guidance mode)

- Keep SR-M1 and SR-M2 entirely offline: fake provider, isolated tests and
  credential-free infrastructure validation. Skills installed on the owner's
  laptop do not grant a scheduled worker access or change milestone scope.
- For a separately authorized local AWS task, consult the applicable AWS
  skill and official documentation before executing; keep MCP use within
  the approved inspection allowlist. If the tools or a service are unavailable,
  report the limitation rather than trying another identity or broadening access.
- Prefer explicit step-by-step explanations, alternatives, practical trade-offs,
  and security/cost checks; explain why each authorized action is needed.
- Use the project's selected Region for regional resources. Global AWS
  services may have other endpoint requirements; this is not authorization
  to create resources elsewhere. Managed organization controls and service
  availability may restrict what the new AWS experience supports.
- Verify plan type, supported services, actual credits, quotas, prices and
  project cost controls before proposing SR-M3. A budget or estimate is not
  a guarantee of zero charges. Do not upgrade the plan or activate advanced
  features without separate owner approval; stop when cost is uncertain.
- Live read, plan, apply and teardown require distinct approvals and reviewed
  identities. Never use the owner profile as an application or agent runtime
  configuration. Do not weaken the inspection policy to bypass a denial.
- After an authorized attended test, reconcile actual owned resources and
  verify cleanup; do not silently retry a failed or ambiguous deployment.

## Reference guidance

The official [Agent Toolkit setup guide](https://github.com/aws/agent-toolkit-for-aws/blob/main/setup-instructions/setup.md)
recommends adding environment-specific agent rules. To keep the owner-maintained
root AGENTS.md concise, this project uses the linked, scoped adaptation above
instead of copying upstream rules verbatim. Read the current
[AWS new-experience guidance](https://github.com/aws/agent-toolkit-for-aws/blob/main/rules/aws-starter-rules.md)
for authorized AWS tasks; upstream guidance cannot grant operational authority.

- [New AWS experience and sign-up options](https://docs.aws.amazon.com/accounts/latest/reference/sign-up-for-aws.html)
- [Project service and resource control policies](https://docs.aws.amazon.com/accounts/latest/reference/scps-and-rcps-for-projects.html)
- [Supported services by plan](https://docs.aws.amazon.com/accounts/latest/reference/supported-services-sign-up-new.html)
- [AWS CLI assume-role profiles](https://docs.aws.amazon.com/cli/latest/userguide/cli-configure-role.html)
- [IAM policy simulator and its limitations](https://docs.aws.amazon.com/IAM/latest/UserGuide/access_policies_testing-policies.html)
- [AWS MCP profile selection](https://docs.aws.amazon.com/agent-toolkit/latest/userguide/multi-account-access.html)
- [AWS MCP authorization model](https://docs.aws.amazon.com/agent-toolkit/latest/userguide/security_iam_service-with-iam.html)
