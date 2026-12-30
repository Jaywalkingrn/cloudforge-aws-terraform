"""Local, credential-free demo CLI. No external services or commands."""
import argparse
import json
from pathlib import Path

from app.blueprint import MAX_BODY, BlueprintError, compile_blueprint, strict_json
from app.engine import Engine, EngineError
from app.revisions import export_revision, import_revision, fork_revision


def main(argv=None):
    p = argparse.ArgumentParser(description="SpawnReady simulated workspace")
    p.add_argument("--db", required=True, type=Path)
    sub = p.add_subparsers(dest="command", required=True)
    create = sub.add_parser("create")
    create.add_argument("blueprint", type=Path)
    create.add_argument("--key", required=True)
    export = sub.add_parser("export")
    export.add_argument("workspace")
    for name in ("import", "fork"):
        sharing = sub.add_parser(name)
        sharing.add_argument("revision", type=Path)
        sharing.add_argument("--key", required=True)
        if name == "fork":
            sharing.add_argument("--name", required=True)
    compare = sub.add_parser("compare")
    compare.add_argument("before")
    compare.add_argument("after")
    get = sub.add_parser("get")
    get.add_argument("workspace")
    events = sub.add_parser("events")
    events.add_argument("workspace")
    submit = sub.add_parser("submit")
    submit.add_argument("workspace")
    submit.add_argument("action", choices=("plan", "start", "verify", "end"))
    submit.add_argument("--key", required=True)
    for name in ("run", "cancel", "job"):
        job = sub.add_parser(name)
        job.add_argument("workspace")
        job.add_argument("job")
    a = p.parse_args(argv)
    try:
        engine = Engine(a.db)
        if a.command == "create":
            with a.blueprint.open("rb") as file:
                result = engine.create(compile_blueprint(strict_json(file.read(MAX_BODY + 1))), a.key)
        elif a.command == "export":
            result = export_revision(compile_blueprint(engine.get(a.workspace)["blueprint"]))
        elif a.command in ("import", "fork"):
            with a.revision.open("rb") as file:
                revision = import_revision(strict_json(file.read(MAX_BODY + 1)))
            if a.command == "fork":
                revision = fork_revision(revision, a.name)
            result = engine.create(revision, a.key)
        elif a.command == "compare":
            result = engine.compare(a.before, a.after)
        elif a.command == "get":
            result = engine.get(a.workspace)
        elif a.command == "events":
            result = engine.events(a.workspace)
        elif a.command == "submit":
            result = engine.enqueue(a.workspace, a.action, a.key)
        else:
            result = getattr(engine, a.command)(a.workspace, a.job)
    except (BlueprintError, EngineError) as exc:
        print(json.dumps({"error": str(exc)}))
        return 2
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
