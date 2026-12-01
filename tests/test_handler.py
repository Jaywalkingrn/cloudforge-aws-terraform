"""Offline response and logging contracts; no cloud SDK or external services."""

import copy
import io
import json
import unittest
from contextlib import redirect_stdout
from types import SimpleNamespace

from app.handler import handler


def event(method="GET", path="/health"):
    return {
        "version": "2.0",
        "rawPath": path,
        "requestContext": {"http": {"method": method, "path": path}},
    }


class HandlerTests(unittest.TestCase):
    def invoke(self, request, context=None):
        output = io.StringIO()
        with redirect_stdout(output):
            response = handler(request, context)
        lines = output.getvalue().splitlines()
        self.assertEqual(len(lines), 1)
        record = json.loads(lines[0])
        self.assertEqual(set(record), {"request_id", "outcome", "status"})
        self.assertEqual(set(response), {
            "statusCode", "headers", "body", "isBase64Encoded",
        })
        self.assertEqual(response["headers"], {"content-type": "application/json"})
        self.assertIs(response["isBase64Encoded"], False)
        self.assertIsInstance(response["body"], str)
        self.assertEqual(record["status"], response["statusCode"])
        return response, record, output.getvalue()

    def assert_not_found(self, request):
        response, record, _ = self.invoke(request)
        self.assertEqual(response["statusCode"], 404)
        self.assertEqual(json.loads(response["body"]), {"error": "not_found"})
        self.assertEqual(record["outcome"], "not_found")

    def test_health_response(self):
        response, record, _ = self.invoke(event())
        self.assertEqual(response["statusCode"], 200)
        self.assertEqual(json.loads(response["body"]), {"status": "ok"})
        self.assertEqual(record["outcome"], "health")

    def test_unknown_routes(self):
        for path in ("/", "/missing", "/health/", "/HEALTH", "/health/extra"):
            with self.subTest(path=path):
                self.assert_not_found(event(path=path))

    def test_wrong_methods(self):
        for method in ("POST", "PUT", "DELETE", "PATCH", "HEAD", "OPTIONS", "get"):
            with self.subTest(method=method):
                self.assert_not_found(event(method=method))

    def test_missing_or_unsupported_version(self):
        for version in (None, "1.0", "3.0", 2, [], {}):
            request = event()
            request["version"] = version
            with self.subTest(version=version):
                self.assert_not_found(request)
        request = event()
        del request["version"]
        self.assert_not_found(request)

    def test_non_object_event(self):
        for request in (None, [], "event", 0, True):
            with self.subTest(request=request):
                self.assert_not_found(request)

    def test_missing_fields(self):
        for key in ("rawPath", "requestContext"):
            request = event()
            del request[key]
            with self.subTest(key=key):
                self.assert_not_found(request)
        request = event()
        del request["requestContext"]["http"]["method"]
        self.assert_not_found(request)

    def test_malformed_nested_context(self):
        for value in (None, [], "context", 1, True):
            for key in ("requestContext", "http"):
                request = event()
                if key == "http":
                    request["requestContext"]["http"] = value
                else:
                    request["requestContext"] = value
                with self.subTest(key=key, value=value):
                    self.assert_not_found(request)
        request = event()
        request["requestContext"] = {}
        self.assert_not_found(request)

    def test_malformed_method_and_path(self):
        for value in (None, [], {}, 0, True):
            request = event()
            request["rawPath"] = value
            with self.subTest(field="rawPath", value=value):
                self.assert_not_found(request)
            request = event()
            request["requestContext"]["http"]["method"] = value
            with self.subTest(field="method", value=value):
                self.assert_not_found(request)

    def test_query_fields_do_not_affect_routing(self):
        request = event()
        request["rawQueryString"] = "path=/missing&secret=sensitive-query"
        request["queryStringParameters"] = {"path": "/missing"}
        response, _, output = self.invoke(request)
        self.assertEqual(response["statusCode"], 200)
        self.assertNotIn("sensitive-query", output)

    def test_no_decoding_or_path_normalization(self):
        for path in ("/%68ealth", "/x/../health", "//health", "/health?x=1"):
            with self.subTest(path=path):
                self.assert_not_found(event(path=path))

    def test_raw_path_is_authoritative(self):
        request = event(path="/missing")
        request["requestContext"]["http"]["path"] = "/health"
        request["routeKey"] = "GET /health"
        self.assert_not_found(request)

    def test_context_request_id_is_logged(self):
        request_id = "f53727b1-455b-4d3a-a2a6-b9caad61ffb8"
        _, record, _ = self.invoke(event(), SimpleNamespace(aws_request_id=request_id))
        self.assertEqual(record["request_id"], request_id)

    def test_missing_context_request_id(self):
        for context in (None, SimpleNamespace(), {}):
            with self.subTest(context=context):
                _, record, _ = self.invoke(event(), context)
                self.assertIsNone(record["request_id"])

    def test_invalid_context_request_ids_are_not_serialized(self):
        for request_id in ("", "id\ninjected", "id\r", "secret/token", "é", "x" * 129,
                           123, [], {}, True):
            with self.subTest(request_id=request_id):
                _, record, _ = self.invoke(event(), SimpleNamespace(aws_request_id=request_id))
                self.assertIsNone(record["request_id"])

    def test_request_id_length_boundary(self):
        _, record, _ = self.invoke(event(), SimpleNamespace(aws_request_id="x" * 128))
        self.assertEqual(record["request_id"], "x" * 128)

    def test_event_request_id_cannot_spoof_correlation(self):
        request = event()
        request["requestContext"]["requestId"] = "spoofed-request-id"
        _, record, output = self.invoke(request)
        self.assertIsNone(record["request_id"])
        self.assertNotIn("spoofed-request-id", output)

    def test_sensitive_event_content_is_excluded_from_logs(self):
        for path in ("/health", "/private/sensitive-path\ninjected"):
            request = event(path=path)
            request.update({
                "headers": {"authorization": "sensitive-header"},
                "body": "sensitive-body",
                "cookies": ["sensitive-cookie"],
                "rawQueryString": "sensitive-query",
                "queryStringParameters": {"token": "sensitive-parameter"},
                "unknown": "sensitive-extra",
            })
            request["requestContext"]["http"]["sourceIp"] = "sensitive-ip"
            with self.subTest(path=path):
                response, _, output = self.invoke(request)
                self.assertNotIn("sensitive", output)
                self.assertNotIn("injected", output)
                self.assertNotIn("sensitive", response["body"])

    def test_event_is_not_mutated(self):
        request = event()
        before = copy.deepcopy(request)
        self.invoke(request)
        self.assertEqual(request, before)

    def test_invocations_have_independent_responses_and_logs(self):
        first, _, _ = self.invoke(event(), SimpleNamespace(aws_request_id="first"))
        first["headers"]["content-type"] = "changed"
        second, record, _ = self.invoke(event(), SimpleNamespace(aws_request_id="second"))
        self.assertEqual(second["headers"]["content-type"], "application/json")
        self.assertEqual(record["request_id"], "second")


if __name__ == "__main__":
    unittest.main()
