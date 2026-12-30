"""Deterministic fake adapter; no AWS SDK, network, shell or external target."""
from __future__ import annotations

from app.blueprint import compile_blueprint
from app.preflight import build_preview


class SimulationFailure(Exception):
    def __init__(self, code="simulated_failure", inventory=()):
        super().__init__(code)
        self.code = code
        self.inventory = list(inventory)


class FakeAdapter:
    """The topology is logical intent, never observed AWS infrastructure."""

    def execute(self, action, workspace):
        blueprint = workspace["blueprint"]
        inventory = workspace["inventory"]
        if action == "plan":
            return {"plan": {"region": blueprint["workspace"]["region"],
                             "nodes": len(blueprint["nodes"]),
                             "connections": len(blueprint["connections"]),
                             "live_cost": None, "live_authorized": False,
                             "offline_preflight": build_preview(
                                 workspace["id"], compile_blueprint(blueprint))}}
        if action == "end":
            return {"inventory": [], "checks": []}
        if action == "start":
            inventory = [{"node": n["name"], "kind": n["kind"],
                          "status": "simulated"} for n in blueprint["nodes"]]
        if action in ("start", "verify"):
            edges = {(e["from"], e["to"], e["port"]) for e in blueprint["connections"]}
            checks = []
            for c in blueprint["checks"]:
                observed = "reachable" if (c["from"], c["to"], c["port"]) in edges else "denied"
                checks.append({**c, "observed": observed, "passed": observed == c["expected"],
                               "evidence": "simulation"})
            return {"inventory": inventory, "checks": checks}
        raise SimulationFailure("unsupported_action")
