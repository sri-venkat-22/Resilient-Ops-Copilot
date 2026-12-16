"""Versioned JSON contracts over the same incident queue as the approval desk."""

import json
import math
import os
import secrets
import sqlite3
from collections.abc import Iterator
from contextlib import closing
from pathlib import Path
from typing import Annotated, Any, Literal

import httpx
from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, Response
from pydantic import Field

from .. import incident, memory, telemetry
from ..db import open_db
from ..model import MODELS, fallback_model
from ..operations.diagnosis import Preconditions
from ..operations.fixtures import Record, load_scenario, memory_seed, scenario_ids
from ..operations.retries import FaultPolicy
from ..prompt import PromptVersion
from ..tracing import trace_id
from ..workflow import QueueFull, checkpoint_path, enqueue
from . import auth, benchmarks, catalog
from .streaming import read_events, stream
from .worker import Worker


class Login(Record):
    username: str = Field(min_length=1)
    password: str = Field(min_length=1)


class CreateRun(FaultPolicy):
    scenario_id: str = Field(pattern=r"^SC-[0-9]{2}$")
    prompt_version: PromptVersion = "v1"
    model: Literal["qwen2.5:3b", "qwen2.5:1.5b"] | None = None
    fallback: Literal["qwen2.5:3b", "qwen2.5:1.5b"] | None = None
    memory: bool = True
    capture: bool = False
    fault: Literal[
        "none",
        "timeout",
        "temporary",
        "malformed",
        "unavailable",
        "missing",
        "changed",
        "interrupt",
        "incomplete",
    ] = "none"


class Decision(Record):
    proposal_id: str = Field(min_length=1)
    hash: str = Field(pattern=r"^sha256:[a-f0-9]{64}$")
    decision: Literal["approve", "reject"]


def describe_preconditions(state_json: str) -> list[str]:
    state = Preconditions.model_validate_json(state_json)
    checks = [
        f"Job {state.job.job_id} is {state.job.status}",
        f"{state.settlement.settled} of {state.settlement.total} trades settled",
        f"{state.file.name} is {'present' if state.file.present else 'absent'}",
    ]
    if state.control:
        checks.extend(
            f"{key} = {value}"
            for key, value in state.control.model_dump(exclude={"evidence_id"}).items()
        )
    return checks


def api_router(path: Path, worker: Worker) -> APIRouter:
    router = APIRouter(prefix="/api/v1")

    def connection() -> Iterator[sqlite3.Connection]:
        with open_db(path) as db:
            yield db

    def current_user(
        request: Request, db: Annotated[sqlite3.Connection, Depends(connection)]
    ) -> dict[str, str] | None:
        return auth.identity(db, request.cookies.get(auth.COOKIE, ""))

    def session(
        user: Annotated[dict[str, str] | None, Depends(current_user)],
    ) -> dict[str, str]:
        if not user:
            raise HTTPException(401, "A current session is required.")
        return user

    def mutation(
        request: Request, user: Annotated[dict[str, str], Depends(session)]
    ) -> dict[str, str]:
        supplied = request.headers.get("X-CSRF-Token", "")
        if not secrets.compare_digest(auth.digest(supplied), user["csrf_hash"]):
            raise HTTPException(403, "Invalid CSRF token.")
        return user

    def operator(user: Annotated[dict[str, str], Depends(mutation)]) -> dict[str, str]:
        if user["role"] != "operator":
            raise HTTPException(403, "An operator account is required.")
        return user

    def require_run(db: sqlite3.Connection, rid: str) -> sqlite3.Row:
        row: sqlite3.Row | None = db.execute(
            "SELECT * FROM runs WHERE id=?", (rid,)
        ).fetchone()
        if row is None:
            raise HTTPException(404, "Unknown run.")
        return row

    @router.post("/sessions")
    def login(
        body: Login,
        request: Request,
        response: Response,
        db: Annotated[sqlite3.Connection, Depends(connection)],
    ) -> dict[str, str]:
        origin = request.headers.get("origin")
        if origin is not None and origin != str(request.base_url).rstrip("/"):
            raise HTTPException(403, "Cross-origin sign-in.")
        token = auth.sign_in(
            db,
            body.username,
            body.password,
            request.client.host if request.client else "local",
        )
        if not token:
            raise HTTPException(401, "Invalid credentials.")
        auth.set_cookie(request, response, token)
        response.headers["Cache-Control"] = "no-store"
        return {"csrf_token": auth.csrf_token(token)}

    @router.delete(
        "/sessions/current", status_code=204, dependencies=[Depends(mutation)]
    )
    def logout(
        request: Request, db: Annotated[sqlite3.Connection, Depends(connection)]
    ) -> Response:
        auth.revoke(db, request.cookies[auth.COOKIE])
        response = Response(status_code=204)
        response.delete_cookie(auth.COOKIE)
        return response

    @router.get("/sessions/current")
    def current(
        user: Annotated[dict[str, str] | None, Depends(current_user)],
        response: Response,
        optional: bool = False,
    ) -> dict[str, str] | None:
        response.headers["Cache-Control"] = "no-store"
        if not user:
            if optional:
                return None
            raise HTTPException(401, "A current session is required.")
        return {k: user[k] for k in ("username", "role", "csrf")}

    @router.get("/models", dependencies=[Depends(session)])
    def models(
        db: Annotated[sqlite3.Connection, Depends(connection)],
    ) -> dict[str, Any]:
        heartbeat = worker.heartbeat_age()
        db.execute("SELECT id FROM runs LIMIT 1").fetchone()
        return {
            **catalog.models(),
            "worker": worker.available(),
            "heartbeat_seconds": round(heartbeat, 1)
            if math.isfinite(heartbeat)
            else None,
            "database": True,
        }

    @router.get("/dashboard/stats", dependencies=[Depends(session)])
    def stats(db: Annotated[sqlite3.Connection, Depends(connection)]) -> dict[str, Any]:
        return catalog.stats(db)

    @router.get("/scenarios", dependencies=[Depends(session)])
    def scenarios() -> list[dict[str, Any]]:
        return [catalog.scenario(sid) for sid in scenario_ids()]

    router.get("/scenarios/{sid}", dependencies=[Depends(session)])(catalog.scenario)
    router.get("/runbooks", dependencies=[Depends(session)])(catalog.books)
    router.get("/runbooks/{bid}", dependencies=[Depends(session)])(catalog.book)
    router.get("/prompts", dependencies=[Depends(session)])(catalog.prompts)

    @router.get("/runs", dependencies=[Depends(session)])
    def runs(
        db: Annotated[sqlite3.Connection, Depends(connection)],
        limit: int = Query(50, ge=1, le=200),
        active: bool = False,
        offset: int = Query(0, ge=0, le=2**63 - 1),
        scenario_id: str | None = None,
        status: str | None = None,
    ) -> list[dict[str, Any]]:
        return [
            catalog.summary(r)
            for r in db.execute(
                """SELECT id AS run_id,scenario_id,status,created_at,updated_at,config_json
            FROM runs WHERE (? IS NULL OR scenario_id=?) AND (? IS NULL OR status=?) AND (NOT ? OR status NOT IN ('resolved','rejected'))
            ORDER BY created_at DESC,rowid DESC LIMIT ? OFFSET ?""",
                (scenario_id, scenario_id, status, status, active, limit, offset),
            )
        ]

    @router.post("/runs", status_code=202)
    def create(
        body: CreateRun,
        idempotency_key: Annotated[
            str, Header(min_length=1, max_length=255, pattern=r".*\S.*")
        ],
        user: Annotated[dict[str, str], Depends(operator)],
        db: Annotated[sqlite3.Connection, Depends(connection)],
    ) -> dict[str, str]:
        if body.scenario_id not in scenario_ids():
            raise HTTPException(404, "Unknown scenario.")
        # A client may retry after a lost response, while Ollama is down or
        # after the server default changed. Reuse the original configuration
        # for implicit selections. enqueue still compares the full request hash.
        prior = db.execute(
            "SELECT config_json FROM runs WHERE creator_id=? AND request_key=?",
            (user["id"], idempotency_key),
        ).fetchone()
        primary = (
            body.model
            if "model" in body.model_fields_set
            else json.loads(prior[0] or "{}").get("model")
            if prior
            else os.getenv("PRIMARY_MODEL") or None
        )
        fallback: str | None = body.fallback
        if primary:
            if primary not in MODELS or primary == fallback:
                raise HTTPException(422, "Choose different supported models.")
            if not fallback:
                fallback = next(m for m in MODELS if m != primary)
            if not prior:
                installed = catalog.models()
                if (
                    primary not in installed["available"]
                    or (body.healing and fallback not in installed["available"])
                    or (body.memory and not installed["memory"])
                ):
                    raise HTTPException(
                        422,
                        "Install the selected Ollama models and memory dependencies first.",
                    )
        elif body.capture or fallback or body.fault in ("malformed", "unavailable"):
            raise HTTPException(422, "Select a live model first.")
        options = {
            "console": True,
            "capture": body.capture,
            "memory": bool(primary and body.memory),
            "fallback": fallback,
            "fault": body.fault,
        }
        try:
            rid = enqueue(
                db,
                load_scenario(body.scenario_id),
                prompt_version=body.prompt_version,
                policy=FaultPolicy(
                    seed=body.seed,
                    fault_rate=body.fault_rate,
                    healing=body.healing,
                    retry_reads=body.retry_reads,
                    read_attempts=body.read_attempts,
                ),
                ollama_model=primary,
                options=options,
                creator_id=user["id"],
                request_key=idempotency_key,
            )
        except QueueFull as exc:
            raise HTTPException(429, str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(409, str(exc)) from exc
        worker.wake.set()
        return {"run_id": rid, "status": "queued"}

    @router.get("/runs/{rid}", dependencies=[Depends(session)])
    def detail(
        rid: str, db: Annotated[sqlite3.Connection, Depends(connection)]
    ) -> dict[str, Any]:
        with db:
            db.execute("BEGIN")
            run = require_run(db, rid)
            row = db.execute(
                "SELECT * FROM proposals WHERE id=? AND run_id=?",
                (run["proposal_id"], rid),
            ).fetchone()
            proposal = None
            if row:
                proposal = {
                    "id": row["id"],
                    "revision": row["revision"],
                    "hash": row["plan_hash"],
                    "tool": row["tool"],
                    "args": json.loads(row["args_json"]),
                    "preconditions": describe_preconditions(row["preconditions_json"]),
                    "runbook_id": row["runbook_id"],
                    "evidence_ids": json.loads(row["evidence_json"]),
                }
            return {
                "run_id": rid,
                "scenario_id": run["scenario_id"],
                "status": run["status"],
                "proposal": proposal,
                "summary": run["summary"],
                "trace_id": trace_id(rid),
                "config": json.loads(run["config_json"] or "{}"),
                "updated_at": run["updated_at"],
                "created_at": run["created_at"],
                "snapshot": incident._snapshot(db, run),
                "initial_settlement": db.execute(
                    """SELECT json_extract((SELECT scenario_json FROM workflow_requests
                       WHERE run_id=?),'$.settlement.settled')""",
                    (rid,),
                ).fetchone()[0],
                "decisions": [
                    dict(d)
                    for d in db.execute(
                        "SELECT operator,decision,decided_at,proposal_id,decisions.plan_hash FROM decisions JOIN proposals ON proposals.id=proposal_id WHERE run_id=? ORDER BY revision",
                        (rid,),
                    )
                ],
                "receipts": [
                    dict(c)
                    for c in db.execute(
                        "SELECT proposal_id,action_json,result_json,committed_at FROM receipts JOIN proposals ON proposals.id=proposal_id WHERE run_id=?",
                        (rid,),
                    )
                ],
            }

    @router.get("/runs/{rid}/events", dependencies=[Depends(session)])
    def events(
        rid: str,
        db: Annotated[sqlite3.Connection, Depends(connection)],
        after: int = Query(0, ge=0, le=2**63 - 1),
        limit: int = Query(100, ge=1, le=500),
    ) -> list[dict[str, Any]]:
        require_run(db, rid)
        return read_events(db, rid, after, limit)

    @router.get("/runs/{rid}/stream", dependencies=[Depends(session)])
    def live_events(
        rid: str,
        request: Request,
        db: Annotated[sqlite3.Connection, Depends(connection)],
        after: int = Query(0, ge=0, le=2**63 - 1),
        last_event_id: Annotated[int, Header(ge=0, le=2**63 - 1)] = 0,
    ) -> Response:
        require_run(db, rid)
        return stream(path, rid, max(after, last_event_id), request)

    @router.get("/runs/{rid}/tools", dependencies=[Depends(session)])
    def tools(
        rid: str, db: Annotated[sqlite3.Connection, Depends(connection)]
    ) -> list[dict[str, Any]]:
        require_run(db, rid)
        return read_events(
            db,
            rid,
            kinds=("tool_completed", "resume_batch", "rerun_job", "rerun_on_standby"),
        )

    @router.get("/runs/{rid}/memory", dependencies=[Depends(session)])
    def context(
        rid: str, db: Annotated[sqlite3.Connection, Depends(connection)]
    ) -> list[dict[str, Any]]:
        require_run(db, rid)
        return read_events(
            db, rid, kinds=("memory_results", "prompt_context", "model_diagnosis")
        )

    @router.get("/memory", dependencies=[Depends(session)])
    def memories(
        db: Annotated[sqlite3.Connection, Depends(connection)],
    ) -> dict[str, Any]:
        return {
            "collection": "verified_incidents_minilm_v1",
            "embedding": "all-minilm",
            "seeds": json.loads(memory_seed()),
            "verified": [
                r.model_dump()
                for b in catalog.books()
                for r in memory.verified_reports(db, "", b.runbook_id)
            ],
        }

    @router.get("/runs/{rid}/llm-exchanges")
    def captures(
        rid: str,
        response: Response,
        user: Annotated[dict[str, str], Depends(session)],
        db: Annotated[sqlite3.Connection, Depends(connection)],
    ) -> list[dict[str, Any]]:
        if user["role"] != "operator":
            raise HTTPException(403, "Raw exchanges require an operator account.")
        response.headers["Cache-Control"] = "no-store"
        require_run(db, rid)
        telemetry.prune(db)
        return [
            {**dict(row), "payload": json.loads(row["payload"])}
            for row in db.execute(
                "SELECT * FROM llm_exchanges WHERE run_id=? ORDER BY rowid", (rid,)
            )
        ]

    @router.post("/runs/{rid}/decisions", status_code=202)
    def decide(
        rid: str,
        body: Decision,
        user: Annotated[dict[str, str], Depends(operator)],
        db: Annotated[sqlite3.Connection, Depends(connection)],
    ) -> dict[str, str]:
        require_run(db, rid)
        try:
            incident.record_decision(
                db,
                rid,
                body.proposal_id,
                body.decision,
                user["username"],
                plan_hash=body.hash,
                actor_id=user["id"],
            )
        except ValueError as exc:
            raise HTTPException(409, str(exc)) from exc
        worker.wake.set()
        return {
            "run_id": rid,
            "proposal_id": body.proposal_id,
            "decision": body.decision,
            "execution_status": "pending" if body.decision == "approve" else "rejected",
        }

    @router.get("/runs/{rid}/report", dependencies=[Depends(session)])
    def report(
        rid: str, db: Annotated[sqlite3.Connection, Depends(connection)]
    ) -> dict[str, Any]:
        row = db.execute("SELECT * FROM reports WHERE run_id=?", (rid,)).fetchone()
        if row is None:
            raise HTTPException(404, "Report unavailable.")
        return {
            "run_id": rid,
            "outcome": row["outcome"],
            "summary": row["summary"],
            "evidence": json.loads(row["evidence_json"]),
            "created_at": row["created_at"],
        }

    @router.get("/health/live")
    def live() -> dict[str, str]:
        return {"status": "live"}

    @router.get("/health/ready")
    def ready() -> dict[str, str]:
        try:
            with open_db(path) as db:
                db.execute("SELECT id FROM runs LIMIT 1").fetchone()
                with closing(
                    sqlite3.connect(
                        checkpoint_path(db).resolve().as_uri() + "?mode=rw", uri=True
                    )
                ) as checkpoints:
                    checkpoints.execute("PRAGMA foreign_keys=ON")
                    checkpoints.execute("PRAGMA busy_timeout=10000")
                    checkpoints.execute(
                        "SELECT thread_id FROM checkpoints LIMIT 1"
                    ).fetchone()
            primary = os.environ.get("PRIMARY_MODEL")
            if primary:
                base = os.environ.get(
                    "OLLAMA_BASE_URL", "http://127.0.0.1:11434"
                ).rstrip("/")
                models = httpx.get(base + "/api/tags", timeout=2)
                models.raise_for_status()
                installed = {item["name"] for item in models.json()["models"]}
                if not {primary, fallback_model(primary)} <= installed or not (
                    {"all-minilm", "all-minilm:latest"} & installed
                ):
                    raise HTTPException(503, "Configured local models unavailable.")
            if not worker.available():
                raise HTTPException(503, "Worker unavailable.")
        except (
            sqlite3.Error,
            OSError,
            ValueError,
            httpx.HTTPError,
            KeyError,
            TypeError,
        ) as exc:
            raise HTTPException(503, "Dependency unavailable.") from exc
        return {"status": "ready"}

    @router.post("/evaluations", status_code=202)
    def evaluate(
        body: benchmarks.Benchmark,
        user: Annotated[dict[str, str], Depends(operator)],
        db: Annotated[sqlite3.Connection, Depends(connection)],
    ) -> dict[str, str]:
        return benchmarks.submit(db, user["id"], body)

    @router.get("/evaluations", dependencies=[Depends(session)])
    def history(
        db: Annotated[sqlite3.Connection, Depends(connection)],
    ) -> list[dict[str, Any]]:
        return benchmarks.jobs(db)

    @router.get("/evaluations/{job}", dependencies=[Depends(session)])
    def benchmark(
        job: str, db: Annotated[sqlite3.Connection, Depends(connection)]
    ) -> dict[str, Any]:
        return benchmarks.jobs(db, job)[0]

    return router
