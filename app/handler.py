"""Small HTTP API payload-v2 handler with allowlisted JSON application logs."""

import json
import re


_REQUEST_ID = re.compile(r"[A-Za-z0-9_-]{1,128}")


def _object(value):
    """Treat missing or malformed JSON objects as empty objects."""
    return value if isinstance(value, dict) else {}


def handler(event, context):
    """Return health only for GET /health; deliberately reject other routes.

    Route using payload-v2 fields without logging any request content. The
    correlation ID comes from the Lambda context, never request input.
    """
    event = _object(event)
    http = _object(_object(event.get("requestContext")).get("http"))
    healthy = (
        event.get("version") == "2.0"
        and http.get("method") == "GET"
        and event.get("rawPath") == "/health"
    )
    status = 200 if healthy else 404
    body = {"status": "ok"} if healthy else {"error": "not_found"}

    request_id = getattr(context, "aws_request_id", None)
    if not isinstance(request_id, str) or not _REQUEST_ID.fullmatch(request_id):
        request_id = None
    # One JSON object per invocation. No root-logger configuration or event dump.
    print(json.dumps({
        "request_id": request_id,
        "outcome": "health" if healthy else "not_found",
        "status": status,
    }, separators=(",", ":")))

    return {
        "statusCode": status,
        "headers": {"content-type": "application/json"},
        "body": json.dumps(body, separators=(",", ":")),
        "isBase64Encoded": False,
    }
