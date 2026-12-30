"""Strict, bounded, declarative SR-M1 blueprint compiler (no cloud access)."""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from typing import Any

MAX_BODY = 32_768
MAX_NODES = 4
MAX_EDGES = 12
MAX_CHECKS = 16
REGION = "us-east-2"
NAME = re.compile(r"[a-z][a-z0-9-]{0,31}")


class BlueprintError(ValueError):
    """Only stable, authored error codes may cross the API boundary."""


def strict_json(raw: bytes) -> Any:
    if len(raw) > MAX_BODY:
        raise BlueprintError("body_too_large")

    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise BlueprintError("duplicate_json_key")
            result[key] = value
        return result

    def invalid_constant(_):
        raise BlueprintError("invalid_json")

    try:
        value = json.loads(raw.decode("utf-8"), object_pairs_hook=pairs,
                           parse_constant=invalid_constant)
        pending = [(value, 0)]
        while pending:
            item, depth = pending.pop()
            if depth > 8:
                raise BlueprintError("invalid_json")
            if isinstance(item, dict):
                pending.extend((child, depth + 1) for child in item.values())
            elif isinstance(item, list):
                pending.extend((child, depth + 1) for child in item)
        return value
    except (UnicodeError, ValueError, RecursionError) as exc:
        if isinstance(exc, BlueprintError):
            raise
        raise BlueprintError("invalid_json") from None


def _obj(value, fields):
    if type(value) is not dict or set(value) != set(fields):
        raise BlueprintError("invalid_fields")
    return value


def _name(value):
    if type(value) is not str or not NAME.fullmatch(value):
        raise BlueprintError("invalid_name")
    return value


def _int(value, low, high, code):
    if type(value) is not int or not low <= value <= high:
        raise BlueprintError(code)
    return value


def _list(value, low, high, code):
    if type(value) is not list or not low <= len(value) <= high:
        raise BlueprintError(code)
    return value


@dataclass(frozen=True)
class Revision:
    fingerprint: str
    canonical: str

    def document(self) -> dict:
        return json.loads(self.canonical)


def compile_blueprint(document: Any) -> Revision:
    root = _obj(document, ("schema_version", "name", "version", "workspace",
                           "nodes", "connections", "checks"))
    _int(root["schema_version"], 1, 1, "unsupported_schema")
    name = _name(root["name"])
    version = _int(root["version"], 1, 2**31 - 1, "invalid_version")
    workspace = _obj(root["workspace"], ("region", "duration_minutes"))
    if workspace["region"] != REGION:
        raise BlueprintError("unsupported_region")
    duration = _int(workspace["duration_minutes"], 5, 120, "invalid_duration")
    nodes = {}
    for node in _list(root["nodes"], 1, MAX_NODES, "invalid_node_count"):
        _obj(node, ("name", "kind"))
        n = _name(node["name"])
        if n in nodes:
            raise BlueprintError("duplicate_node")
        if node["kind"] != "linux-test-node":
            raise BlueprintError("unsupported_node_kind")
        nodes[n] = {"name": n, "kind": "linux-test-node"}

    def connection(x):
        a, b = _name(x["from"]), _name(x["to"])
        if a == b or a not in nodes or b not in nodes:
            raise BlueprintError("invalid_node_reference")
        if x["protocol"] != "tcp":
            raise BlueprintError("unsupported_protocol")
        port = _int(x["port"], 1024, 65535, "invalid_port")
        return a, b, port

    def edge(k):
        return {"from": k[0], "to": k[1], "protocol": "tcp", "port": k[2]}

    edges = set()
    for item in _list(root["connections"], 0, MAX_EDGES, "invalid_edge_count"):
        _obj(item, ("from", "to", "protocol", "port"))
        k = connection(item)
        if k in edges:
            raise BlueprintError("duplicate_connection")
        edges.add(k)
    checks = {}
    for item in _list(root["checks"], 0, MAX_CHECKS, "invalid_check_count"):
        _obj(item, ("type", "from", "to", "protocol", "port", "expected"))
        if item["type"] != "connectivity":
            raise BlueprintError("unsupported_check")
        k = connection(item)
        expected = item["expected"]
        if expected not in ("reachable", "denied"):
            raise BlueprintError("invalid_expected_result")
        if k in checks:
            raise BlueprintError("duplicate_check")
        checks[k] = expected

    canonical = json.dumps({
        "schema_version": 1, "name": name, "version": version,
        "workspace": {"region": REGION, "duration_minutes": duration},
        "nodes": [nodes[n] for n in sorted(nodes)],
        "connections": [edge(k) for k in sorted(edges)],
        "checks": [{"type": "connectivity", **edge(k), "expected": checks[k]}
                   for k in sorted(checks)],
    }, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return Revision(hashlib.sha256(canonical.encode("ascii")).hexdigest(), canonical)
