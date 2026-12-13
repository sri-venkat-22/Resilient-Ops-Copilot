"""Versioned JSON contracts over the same incident queue as the approval desk."""

import json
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

from .. import incident
from ..db import open_db
from ..model import fallback_model
from ..operations.diagnosis import Preconditions
from ..operations.fixtures import Record, load_scenario, scenario_ids
from ..operations.retries import FaultPolicy
from ..prompt import PromptVersion
from ..workflow import QueueFull, checkpoint_path, enqueue
from . import auth
from .worker import Worker


class Login(Record):
    username: str = Field(min_length=1)
    password: str = Field(min_length=1)


class CreateRun(FaultPolicy):
    scenario_id: str = Field(pattern=r"^SC-[0-9]{2}$")
    prompt_version: PromptVersion = "v1"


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

    def session(
        request: Request, db: Annotated[sqlite3.Connection, Depends(connection)]
    ) -> dict[str, str]:
        user = auth.identity(db, request.cookies.get(auth.COOKIE, ""))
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

    @router.get("/scenarios", dependencies=[Depends(session)])
    def scenarios() -> list[dict[str, str]]:
        return [
            {
                "scenario_id": s.scenario_id,
                "fixture_version": s.fixture_version,
                "runbook_id": s.runbook_id,
                "job_id": s.job.job_id,
            }
            for s in map(load_scenario, scenario_ids())
        ]

    @router.get("/runs", dependencies=[Depends(session)])
    def runs(
        db: Annotated[sqlite3.Connection, Depends(connection)],
        limit: int = Query(50, ge=1, le=200),
    ) -> list[dict[str, Any]]:
        return [
            dict(r)
            for r in db.execute(
                """SELECT id AS run_id,scenario_id,status,created_at,updated_at
            FROM runs ORDER BY created_at DESC,rowid DESC LIMIT ?""",
                (limit,),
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
        try:
            rid = enqueue(
                db,
                load_scenario(body.scenario_id),
                prompt_version=body.prompt_version,
                policy=FaultPolicy(
                    seed=body.seed,
                    fault_rate=body.fault_rate,
                    healing=body.healing,
                    read_attempts=body.read_attempts,
                ),
                ollama_model=os.environ.get("PRIMARY_MODEL") or None,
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
        }

    @router.get("/runs/{rid}/events", dependencies=[Depends(session)])
    def events(
        rid: str,
        db: Annotated[sqlite3.Connection, Depends(connection)],
        after: int = Query(0, ge=0),
        limit: int = Query(100, ge=1, le=500),
    ) -> list[dict[str, Any]]:
        require_run(db, rid)
        return [
            {
                "id": r["id"],
                "event_key": r["event_key"],
                "kind": r["kind"],
                "trace_id": r["trace_id"],
                "at": r["at"],
                "data": json.loads(r["data_json"]),
            }
            for r in db.execute(
                "SELECT * FROM events WHERE run_id=? AND id>? ORDER BY id LIMIT ?",
                (rid, after, limit),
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
        except (sqlite3.Error, OSError, ValueError, httpx.HTTPError, KeyError) as exc:
            raise HTTPException(503, "Dependency unavailable.") from exc
        return {"status": "ready"}

    return router
