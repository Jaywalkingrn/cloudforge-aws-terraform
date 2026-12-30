"""Offline SR-M2 candidate: trusted module input and synthetic cost preview.

This never runs Terraform, contacts AWS, or grants execution authority.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import uuid
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, ROUND_CEILING
from pathlib import Path

from app.blueprint import MAX_BODY, Revision, compile_blueprint, strict_json

MODULE = Path(__file__).resolve().parents[1] / "infra" / "workspace"
MODULE_FILES = ("versions.tf", "variables.tf", "main.tf", "outputs.tf", "tests/offline.tftest.hcl")
SENTINEL_AMI = "ami-00000000000000000"
USD_LIMIT = Decimal("1.00")
HOURS_PER_MONTH = Decimal(730)
DECIMAL_PRICE = re.compile(r"(?:0|[1-9][0-9]{0,4})(?:\.[0-9]{1,8})?")


class PreflightError(ValueError):
    pass


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def digest(obj):
    return hashlib.sha256(canonical(obj).encode("ascii")).hexdigest()


def module_digest(root=MODULE):
    records = []
    for filename in MODULE_FILES:
        p = Path(root) / filename
        if not p.is_file() or p.is_symlink():
            raise PreflightError("unavailable_module_source")
        records.append({"path": filename, "sha256": hashlib.sha256(p.read_bytes()).hexdigest()})
    return digest(records)


def workspace_id(value):
    try:
        parsed = uuid.UUID(value)
        if parsed.version != 4 or str(parsed) != value:
            raise ValueError
    except (ValueError, AttributeError, TypeError):
        raise PreflightError("invalid_workspace_id") from None
    return value


@dataclass(frozen=True)
class PriceFixture:
    """Illustrative prices only; cannot authorize live use."""
    compute_usd_per_hour: str
    storage_usd_per_gb_month: str
    source: str = "synthetic-fixture-v1"

    def values(self):
        result = []
        if self.source != "synthetic-fixture-v1":
            raise PreflightError("untrusted_price_source")
        for p in (self.compute_usd_per_hour, self.storage_usd_per_gb_month):
            if type(p) is not str or not DECIMAL_PRICE.fullmatch(p):
                raise PreflightError("invalid_price")
            try:
                value = Decimal(p)
            except InvalidOperation:
                raise PreflightError("invalid_price") from None
            if not value.is_finite() or value <= 0:
                raise PreflightError("invalid_price")
            result.append(value)
        return result


def build_preview(wid, revision: Revision, price: PriceFixture | None = None, *, module_root=MODULE):
    workspace_id(wid)
    # Validate again at trust boundary; a Revision supplied by local code cannot
    # smuggle unvalidated blueprint fields or a forged fingerprint.
    validated = compile_blueprint(revision.document())
    if revision != validated:
        raise PreflightError("revision_integrity_mismatch")
    d = validated.document()
    topology = {
        "workspace_id": wid,
        "nodes": [n["name"] for n in d["nodes"]],
        "connections": [{"source": e["from"], "destination": e["to"], "port": e["port"]}
                        for e in d["connections"]],
        "ami_id": SENTINEL_AMI,
    }
    count = len(topology["nodes"])
    hours = Decimal(d["workspace"]["duration_minutes"]) / Decimal(60)
    known = False
    estimate = None
    verdict = "deny_unknown_price"
    snapshot = None
    if price is not None:
        compute, storage = price.values()
        amount = count * hours * compute + count * 8 * hours * storage / HOURS_PER_MONTH
        estimate = str(amount.quantize(Decimal("0.000001"), rounding=ROUND_CEILING))
        known = True
        verdict = "within_demo_limit" if Decimal(estimate) <= USD_LIMIT else "deny_demo_limit"
        snapshot = {"source": price.source, "compute_usd_per_hour": str(compute),
                    "storage_usd_per_gb_month": str(storage)}
    result = {
        "schema_version": 1, "mode": "offline_preflight", "workspace_id": wid,
        "blueprint_fingerprint": revision.fingerprint, "module_fingerprint": module_digest(module_root),
        "module_inputs": topology,
        "resource_intent": {"vpcs": 1, "private_subnets": 1, "nodes": count,
                            "security_groups": count, "directed_rules": 2 * len(topology["connections"]),
                            "root_volume_gb": count * 8, "public_ips": 0, "nat_gateways": 0},
        "cost": {"evidence": "synthetic" if known else "unknown", "currency": "USD",
                 "snapshot": snapshot, "demo_estimated_usd": estimate,
                 "demo_limit_usd": str(USD_LIMIT), "verdict": verdict, "live_estimated_usd": None},
        "live_authorized": False,
        "blockers": ["offline_only", "unverified_provider_lock", "unreviewed_live_price_and_ownership",
                     "no_deployable_ami", "no_live_plan"],
    }
    result["preview_fingerprint"] = digest(result)
    return result


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("blueprint", type=Path)
    p.add_argument("--workspace-id", required=True)
    p.add_argument("--demo-prices", action="store_true",
                   help="Use explicitly synthetic rates solely to exercise cost math")
    a = p.parse_args(argv)
    try:
        with a.blueprint.open("rb") as f:
            r = compile_blueprint(strict_json(f.read(MAX_BODY + 1)))
        price = PriceFixture("0.01", "0.10") if a.demo_prices else None
        print(json.dumps(build_preview(a.workspace_id, r, price), indent=2))
    except (ValueError, OSError) as exc:
        print(json.dumps({"error": "preflight_failed"}))
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
