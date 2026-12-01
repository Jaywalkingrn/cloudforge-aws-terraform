# CloudForge

A Cloud/DevOps portfolio project building toward reproducible AWS infrastructure,
credential-free verification, and least-privilege operations.

M0 and the local M1-A application foundation are owner-accepted. The December 1,
2026 acceptance review confirmed 19 passing unit-test methods (exit 0).
Terraform, CI, AWS integration, and deployment are future,
separately authorized work; no live service or production readiness is claimed.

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

See [architecture](ARCHITECTURE.md), [requirements](doc/spec.md),
[approved scope](doc/implementation-plan.md), and
[security decisions](doc/decisions.md). M1-B and later milestones require separate
owner approval.
