# CloudForge

A Cloud/DevOps portfolio project building toward reproducible AWS infrastructure,
credential-free verification, and least-privilege operations.

M0 and the local M1-A application foundation are owner-accepted. The December 1,
2026 acceptance review confirmed 19 passing unit-test methods (exit 0).
The bounded M1-B offline foundation is authorized; no live AWS service,
CI execution, or production readiness is claimed.

The standard-library Python handler accepts HTTP API payload format 2.0:

| Request | Response |
| --- | --- |
| `GET /health` | 200, `{"status":"ok"}` |
| Other method/path or malformed routing fields | 404, `{"error":"not_found"}` |

Responses use JSON content type. Each invocation emits one JSON log record with
only the Lambda context request ID (validated or null), normalized outcome, and
status. Request bodies, headers, cookies, query strings, IPs, and paths are excluded.

From the repository root, with the reviewed Python 3.14.10 selected:

```text
python -B -m unittest discover -s tests -p "test_*.py" -v
```

No installation, cloud SDK, credentials, or network access is required for these
tests. On Windows, select an independently verified executable explicitly when
PATH resolves another interpreter. See [verification evidence](doc/testing.md)
for the actual executable, result, and security limitations.

The handler is `app/handler.py`; future Lambda packaging will expose
`handler.handler`. Infrastructure and packaging are outside M1-A.

## Offline infrastructure skeleton

The M1-B feature branch adds a resource-free Terraform root in `infra/`.
It declares the existing selected versions (Terraform 1.17.2, AWS provider
6.74.0, Archive provider 2.8.1), input-validation declarations and local-only
outputs. No backend, managed resource, data source, module or deployment
is defined. Defaults are `cloudforge`, `dev`, and `ca-central-1`
(region-name syntax only, not region availability).

Source-only checks (no installations, network, Terraform, or Trivy):

```text
python -B scripts/verify_source.py
python -B scripts/verify_dependency_artifacts.py --metadata-only
python -B -m unittest discover -s tests -p "test_*.py" -v
```

The strict source contract checks the approved file inventory and token
sequences, including a deliberately insecure, static-scan-only fixture in
`tests/fixtures/insecure-s3/`. Never initialize, plan, apply, or deploy that
fixture. These checks are not an HCL parser, Terraform validation, a provider
lock, or an actual security scan. See [operations](doc/operations.md) and
[dependency review](doc/decisions.md) for the execution gates. The locally
observed Linux check uses CPython 3.12.16; selected Python 3.14.10 remains
unchanged and has not been retested here.

The dependency metadata check validates six reviewed, unsigned release
coordinates. The separate local artifact mode compares SHA-256 digests only;
it does not authenticate signatures, generate a provider lock, download or
execute any dependency. Only synthetic archive bytes were tested. See the
[artifact evidence procedure](doc/operations.md#offline-dependency-digest-evidence).

See [architecture](ARCHITECTURE.md), [requirements](doc/spec.md),
[approved scope](doc/implementation-plan.md), and
[security decisions](doc/decisions.md). M1-B remains incomplete; M2 and later
milestones require separate owner approval.
