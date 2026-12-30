"""Portable immutable intent and deterministic, simulation-only comparisons."""
from __future__ import annotations

import re

from app.blueprint import BlueprintError, Revision, compile_blueprint

HASH = re.compile(r"[0-9a-f]{64}")


def exact(value, fields):
    if type(value) is not dict or set(value) != set(fields):
        raise BlueprintError("invalid_fields")
    return value


def export_revision(revision: Revision) -> dict:
    return {"schema_version": 1, "fingerprint": revision.fingerprint,
            "blueprint": revision.document()}


def import_revision(envelope) -> Revision:
    exact(envelope, ("schema_version", "fingerprint", "blueprint"))
    if type(envelope["schema_version"]) is not int or envelope["schema_version"] != 1:
        raise BlueprintError("unsupported_share_schema")
    fingerprint = envelope["fingerprint"]
    if type(fingerprint) is not str or not HASH.fullmatch(fingerprint):
        raise BlueprintError("invalid_fingerprint")
    revision = compile_blueprint(envelope["blueprint"])
    if revision.fingerprint != fingerprint:
        raise BlueprintError("fingerprint_mismatch")
    return revision


def fork_revision(revision: Revision, name) -> Revision:
    doc = revision.document()
    if name == doc["name"]:
        raise BlueprintError("fork_name_unchanged")
    doc.update(name=name, version=1)
    return compile_blueprint(doc)


def _edge(item):
    return (item["from"], item["to"], item["protocol"], item["port"])


def _diff(left, right, key):
    a, b = {key(x): x for x in left}, {key(x): x for x in right}
    return {"added": [b[k] for k in sorted(b.keys() - a.keys())],
            "removed": [a[k] for k in sorted(a.keys() - b.keys())],
            "changed": [{"before": a[k], "after": b[k]}
                        for k in sorted(a.keys() & b.keys()) if a[k] != b[k]]}


def compare_revisions(left: Revision, right: Revision) -> dict:
    a, b = left.document(), right.document()
    return {"before_fingerprint": left.fingerprint, "after_fingerprint": right.fingerprint,
            "identical": left.fingerprint == right.fingerprint,
            "configuration": _diff(
                [{"field": k, "value": v} for k, v in
                 {"name": a["name"], "version": a["version"], **a["workspace"]}.items()],
                [{"field": k, "value": v} for k, v in
                 {"name": b["name"], "version": b["version"], **b["workspace"]}.items()],
                lambda item: item["field"]),
            "nodes": _diff(a["nodes"], b["nodes"], lambda item: item["name"]),
            "connections": _diff(a["connections"], b["connections"], _edge),
            "checks": _diff(a["checks"], b["checks"], _edge),
            "evidence": {"mode": "intent_only", "live_authorized": False}}


def _observations(workspace):
    # Return only recognized check results matching the immutable intended check.
    intended = {_edge(c): c for c in workspace["blueprint"]["checks"]}
    fields = ("type", "from", "to", "protocol", "port", "expected")
    result = []
    for item in workspace["checks"]:
        if (type(item) is not dict or not all(k in item for k in fields)
                or item.get("evidence") != "simulation"
                or item.get("observed") not in ("reachable", "denied")
                or type(item.get("passed")) is not bool):
            continue
        declared = {k: item[k] for k in fields}
        try:
            approved = intended.get(_edge(declared))
        except TypeError:
            continue
        if approved != declared or item["passed"] != (item["observed"] == item["expected"]):
            continue
        result.append({**declared, "observed": item["observed"], "passed": item["passed"],
                       "evidence": "simulation"})
    return sorted(result, key=_edge)


def compare_workspaces(left, right):
    a, b = (compile_blueprint(w["blueprint"]) for w in (left, right))
    result = compare_revisions(a, b)
    ao, bo = _observations(left), _observations(right)
    result["evidence"] = {
        "mode": "simulation", "live_authorized": False,
        "semantics": "last_recorded_checks_not_fresh_network_measurements",
        "before": {"state": left["state"], "recorded": len(ao),
                   "expected": len(a.document()["checks"])},
        "after": {"state": right["state"], "recorded": len(bo),
                  "expected": len(b.document()["checks"])},
        # Added/removed records mean evidence availability changes, not pass/fail.
        # Only "changed" compares an observation present on both sides.
        "outcomes": _diff(ao, bo, _edge),
    }
    return result
