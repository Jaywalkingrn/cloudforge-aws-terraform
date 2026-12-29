# SpawnReady

**Cloud infrastructure, ready when you are.**

SpawnReady is an evolving, open-source infrastructure orchestration project for
creating, reproducing and troubleshooting temporary AWS environments. It is
designed for developers, infrastructure engineers and students who need a
working network of services, not just a single cloud-hosted development shell.

> **Development status:** SpawnReady is the approved redesign of CloudForge.
> The repository currently contains the accepted local Python health-handler
> foundation and its tests. The blueprint engine, Terraform workspace
> provisioning, dashboard, and live AWS verification are planned, not yet
> implemented. There is no public deployment.

## The problem

An infrastructure problem is rarely reproducible from a screenshot or a list of
commands. A developer may need the same subnets, Linux services, firewall rules,
dependencies and software configuration as another developer before they can
even investigate it. Setting up those environments manually takes time; leaving
them running can consume cloud resources and credits.

SpawnReady aims to make a **versioned infrastructure blueprint** the unit of
reproduction. A blueprint describes the intended environment and its expected
behavior. The platform previews the required resources and policy checks,
provisions an authorized workspace, verifies its behavior, and tracks cleanup.
A colleague can eventually fork the same definition, test a change and compare
the resulting configuration and checks.

This is a focused design for reproducible distributed environments and small
cloud troubleshooting exercises. It does not claim to invent cloud sandboxes,
infrastructure as code or remote development environments.

## Example: reproduce a connectivity problem

A developer cannot reach a private service from an application node. Instead
of recreating an entire environment from informal instructions, they would:

1. Define the network, nodes, allowed connections and expected checks in a
   blueprint.
2. Review the proposed AWS resources, estimated cost and security boundaries.
3. Start an explicitly authorized, time-bounded workspace.
4. Run a connectivity check from the application node to the private service.
5. Compare the failing and corrected blueprint revisions, including their
   verification results.
6. Terminate the workspace and confirm that its owned resources are gone.

The diagram is a **planned example**, not a screenshot of a running system.

```mermaid
flowchart LR
  D[Developer] --> W[SpawnReady workspace]
  subgraph VPC[Isolated AWS VPC]
    A[Application node]
    B[Private test service]
    A -->|Allowed connection| B
  end
  W --> A
  W --> T[Validation results]
  A --> T
```

## How SpawnReady is intended to work

```mermaid
flowchart TD
  UI[Local dashboard or CLI] --> API[Python / FastAPI control plane]
  API --> B[Blueprint validation and versioning]
  API --> O[Orchestration and workspace state]
  O --> P[Policy and cost checks]
  P --> R[Terraform plan and approved runner]
  R --> AWS[AWS VPC, EC2, IAM and Systems Manager]
  AWS --> V[Connectivity and resource checks]
  V --> O
  O --> E[Sanitized evidence and cleanup reconciliation]
```

- **Blueprints** define desired infrastructure and expected tests in a portable,
  versioned format. They should be declarative, not arbitrary executable input.
- **Orchestration** manages lifecycle transitions, retries, failures, resource
  ownership and expiration. It will not equate a successful Terraform command
  with a verified healthy workspace.
- **Terraform** expresses the AWS resources in reviewed modules so that
  infrastructure is repeatable and inspectable.
- **Verification** compares expected and observed behavior through bounded
  checks against only the project's own resources.
- **CostGuard** will estimate resource costs, enforce configurable resource
  quotas and prevent launches without an approved plan. Estimates, quotas and
  budget alerts are not a guarantee against charges.
- **Reconciliation** checks actual owned resources after a deployment or
  cleanup rather than trusting only local application state.

### Proposed blueprint (illustrative, not executable today)

```yaml
schema_version: 1
name: private-service-demo
version: 1
workspace:
  duration_minutes: 60
  region: ca-central-1
nodes:
  - name: application
    kind: linux-test-node
  - name: service
    kind: linux-test-node
connections:
  - from: application
    to: service
    protocol: tcp
    port: 8080
checks:
  - type: connectivity
    from: application
    to: service
    protocol: tcp
    port: 8080
    expected: reachable
```

The initial supported topology and schema will be deliberately small. The
service can be a benign test listener rather than a production database.
The blueprint refers only to nodes owned by the same workspace.

## Technology choices

| Layer | Planned technology | Reason |
| --- | --- | --- |
| Control plane | Python, FastAPI | Readable API contracts and an ecosystem for cloud orchestration. |
| AWS integration | Boto3 | AWS resource discovery and authorized operations. |
| Infrastructure | Terraform | Versioned, reviewable infrastructure plans. |
| Networking and compute | AWS VPC, security groups, EC2 | Observe real network boundaries and independently provisioned nodes. |
| Management access | IAM, Systems Manager | Avoid public inbound SSH for the initial design. |
| Workspace persistence | SQLite initially; evaluate DynamoDB/S3 later | Start with a small durable single-user state store; defer distributed infrastructure until needed. |
| Frontend | React, TypeScript | Present actual topology, lifecycle, checks and evidence clearly. |
| CI and tests | pytest, isolated Terraform tests, GitHub Actions | Validate behavior without cloud credentials; publish only genuine results. |
| Observability | Structured logs; CloudWatch where approved | Trace lifecycle events without exposing sensitive data. |
| Optional systems agent | C, only if justified | A bounded Linux diagnostic component could provide lower-level systems insight; Python is sufficient for the initial checks. |

AWS Lambda, SQS, EventBridge and other managed components remain candidates for a
later hosted control plane. No service is selected merely to increase the
technology count. See [architecture](ARCHITECTURE.md) for trust boundaries,
state and recovery decisions.

## What you can run today

The original CloudForge application foundation implements an AWS HTTP API v2
event handler, not the future FastAPI control plane. Its strict local contract:

| Request | Response |
| --- | --- |
| Exact `GET /health` with a supported event | `200`, `{"status":"ok"}` |
| Other method/path or malformed routing fields | `404`, `{"error":"not_found"}` |

The standard-library code requires no AWS credentials or third-party
packages. From the repository root with an appropriate Python executable:

```bash
python -B -m unittest discover -s tests -p "test_*.py" -v
```

The 19 accepted tests are preserved. A redesign preflight on Linux/Python
3.12.16 ran the exact source/test files and all 19 passed locally; see
[verification evidence](doc/testing.md) for attribution, source hashes and
limitations. This is not verification of the planned API, infrastructure,
cloud deployment or dashboard.

## Roadmap

| Milestone | Goal | Status |
| --- | --- | --- |
| SR-M0 | Redesign, specification, architecture and migration | Approved documentation scope; review before merge |
| SR-M1 | Validated blueprints, persistent lifecycle state, offline engine | Planned; separately authorize |
| SR-M2 | Reviewed Terraform modules, policy/cost planning and offline tests | Planned; separately authorize |
| SR-M3 | Attended, approved AWS provisioning, checks and verified cleanup | Planned; credit and operation approvals required |
| SR-M4 | Dashboard, versioned topology, workspace history | Planned |
| SR-M5 | Blueprint sharing, forking and revision comparisons | Planned |
| SR-M6 | Recovery, independent expiration enforcement and reconciliation | Planned; prerequisite to unattended sessions |
| SR-M7 | Reproducible demonstration, benchmarks, documentation and release | Planned |

Milestone acceptance is evidence-based. A README checkbox, mock test or
successful plan does not establish a functioning live deployment.

## Security, cost and limitations

- The first working release is single-owner, with small allowlisted Linux
  environments; no public multi-tenant provisioning or arbitrary cloud code.
- Use short-lived or approved AWS identities, narrow permissions, scoped
  resource ownership, encrypted state and secret-free Git history.
- No unapproved AWS API access, apply, destroy, provisioning, or chargeable
  services. Verify actual credits, eligibility, resource prices and account
  limits before any live milestone. The default out-of-pocket limit is CAD $0.
- No unattended live workspace until independent expiry/recovery and cleanup
  have been tested. During attended tests, verify cleanup before ending.
- Real cloud availability, resource cost, performance, network behavior,
  security and cleanup remain unverified until demonstrated.

## Documentation

- [Architecture](ARCHITECTURE.md)
- [Product specification and acceptance criteria](doc/spec.md)
- [Implementation plan and approval gates](doc/implementation-plan.md)
- [Engineering decisions and historical dispositions](doc/decisions.md)
- [Verification evidence](doc/testing.md)

The repository preserves CloudForge's original history and accepted work.
The previous Terraform redesign draft is retained separately for review; its
old Lambda-specific requirements are not automatically carried forward.

License: [MIT](LICENSE).
