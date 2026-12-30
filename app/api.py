"""Loopback-first JSON interface for the offline simulation engine."""
from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, Header, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app.blueprint import MAX_BODY, BlueprintError, compile_blueprint, strict_json
from app.engine import Engine, EngineError
from app.revisions import compare_revisions, exact, export_revision, fork_revision, import_revision


async def read_json(request):
    if request.headers.get("content-type", "").split(";", 1)[0].strip().lower() != "application/json":
        raise EngineError("json_required", 415)
    data = bytearray()
    async for chunk in request.stream():
        if len(data) + len(chunk) > MAX_BODY:
            raise EngineError("body_too_large", 413)
        data.extend(chunk)
    return strict_json(bytes(data))


def create_app(db: Path | str, *, engine: Engine | None = None):
    engine = engine if engine is not None else Engine(db)
    api = FastAPI(title="SpawnReady — offline simulation", version="1.0",
                  description="Local single-owner simulation. No AWS access or live approvals.")
    api.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])

    @api.middleware("http")
    async def local_guard(request, call_next):
        # Defense against cross-origin form submissions. Not authentication.
        if request.method not in ("GET", "HEAD", "OPTIONS") and request.headers.get("x-spawnready-local") != "1":
            return JSONResponse({"error": "local_header_required"}, status_code=403)
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        return response

    @api.exception_handler(BlueprintError)
    async def blueprint_error(_, exc):
        code = str(exc)
        return JSONResponse({"error": code}, status_code=413 if code == "body_too_large" else 422)

    @api.exception_handler(EngineError)
    async def engine_error(_, exc):
        return JSONResponse({"error": exc.code}, status_code=exc.status)

    @api.exception_handler(RequestValidationError)
    async def invalid_request(_, _exc):
        return JSONResponse({"error": "invalid_request"}, status_code=422)

    @api.get("/health")
    def health():
        return {"status": "ok", "mode": "simulation", "live_authorized": False}

    @api.post("/v1/blueprints/validate")
    async def validate(request: Request):
        revision = compile_blueprint(await read_json(request))
        return {"fingerprint": revision.fingerprint, "blueprint": revision.document(), "mode": "simulation"}

    @api.post("/v1/workspaces", status_code=201)
    async def create(request: Request, idempotency_key: str = Header()):
        revision = compile_blueprint(await read_json(request))
        return await run_in_threadpool(engine.create, revision, idempotency_key)

    @api.get("/v1/workspaces/{wid}/revision")
    def revision(wid: str):
        return export_revision(compile_blueprint(engine.get(wid)["blueprint"]))

    @api.post("/v1/revisions/import", status_code=201)
    async def import_shared(request: Request, idempotency_key: str = Header()):
        imported = import_revision(await read_json(request))
        return await run_in_threadpool(engine.create, imported, idempotency_key)

    @api.post("/v1/revisions/fork", status_code=201)
    async def fork_shared(request: Request, idempotency_key: str = Header()):
        data = exact(await read_json(request), ("revision", "name"))
        forked = fork_revision(import_revision(data["revision"]), data["name"])
        return await run_in_threadpool(engine.create, forked, idempotency_key)

    @api.post("/v1/revisions/compare")
    async def compare_shared(request: Request):
        data = exact(await read_json(request), ("before", "after"))
        return compare_revisions(import_revision(data["before"]), import_revision(data["after"]))

    @api.post("/v1/workspaces/compare")
    async def compare_saved(request: Request):
        data = exact(await read_json(request), ("before", "after"))
        if any(type(data[k]) is not str or len(data[k]) > 128 for k in ("before", "after")):
            raise EngineError("invalid_workspace", 422)
        return await run_in_threadpool(engine.compare, data["before"], data["after"])

    @api.get("/v1/workspaces/{wid}")
    def workspace(wid: str):
        return engine.get(wid)

    @api.get("/v1/workspaces/{wid}/events")
    def events(wid: str, after: int = 0):
        if not 0 <= after <= 2**63 - 1:
            raise EngineError("invalid_cursor", 400)
        rows = engine.events(wid, after)
        return {"events": rows, "next_after": rows[-1]["seq"] if rows else after, "mode": "simulation"}

    @api.post("/v1/workspaces/{wid}/jobs", status_code=202)
    async def enqueue(wid: str, request: Request, idempotency_key: str = Header()):
        data = await read_json(request)
        if type(data) is not dict or set(data) != {"action"}:
            raise EngineError("invalid_fields", 422)
        return await run_in_threadpool(engine.enqueue, wid, data["action"], idempotency_key)

    @api.get("/v1/workspaces/{wid}/jobs/{jid}")
    def job(wid: str, jid: str):
        return engine.job(wid, jid)

    @api.post("/v1/workspaces/{wid}/jobs/{jid}/run")
    def run(wid: str, jid: str):
        return engine.run(wid, jid)

    @api.post("/v1/workspaces/{wid}/jobs/{jid}/cancel")
    def cancel(wid: str, jid: str):
        return engine.cancel(wid, jid)

    return api
