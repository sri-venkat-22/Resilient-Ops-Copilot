"""Checkpointed, single-worker settlement graph and its synchronous CLI services."""

import fcntl
import hashlib
import json
import os
import sqlite3
from pathlib import Path
from typing import Any, Literal, TypedDict
from uuid import uuid4

from langchain_core.runnables import RunnableConfig
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from pydantic import ValidationError

from . import incident, model, model_recovery, telemetry
from .incident import Choice, report
from .operations.fixtures import Scenario
from .operations.investigation import Investigation, investigate
from .operations.retries import (
    DEFAULT_READ_ATTEMPTS,
    FaultPolicy,
    ReadEvent,
    ReadExhausted,
    ReadSession,
)
from .prompt import Prompt, PromptVersion, load_prompt
from .tracing import created, node

__all__ = ["decide", "enqueue", "report", "start", "work"]


class State(TypedDict, total=False):
    run_id: str
    review_json: str
    review_error: str
    read_events: list[ReadEvent]
    evidence_json: str
    proposal_id: str
    step: str
    evidence_ids: list[str]
    diagnosis: str
    verification_result: str
    route: Literal["review", "execute", "done"]


def build_graph(
    db: sqlite3.Connection, saver: SqliteSaver
) -> CompiledStateGraph[State, None, State, State]:
    def fixture(run_id: str) -> Scenario:
        row = db.execute(
            "SELECT scenario_json FROM workflow_requests WHERE run_id=?", (run_id,)
        ).fetchone()
        return Scenario.model_validate_json(row[0])

    @node
    def collect(state: State) -> State:
        # A saved Week 1 proposal can enter the graph at its existing review point.
        run_id = state["run_id"]
        existing = db.execute(
            "SELECT status,config_json FROM runs WHERE id=?", (run_id,)
        ).fetchone()
        if existing and existing["status"] not in ("queued", "investigating"):
            return {}
        scenario = fixture(run_id)
        current_file = None
        if existing:
            with db:
                db.execute(
                    "UPDATE runs SET status='investigating',updated_at=strftime('%Y-%m-%dT%H:%M:%fZ','now') WHERE id=?",
                    (run_id,),
                )
                # Older queued records may predate resource creation at enqueue.
                if (
                    existing["config_json"] is None
                    and not db.execute(
                        "SELECT 1 FROM resources WHERE run_id=?", (run_id,)
                    ).fetchone()
                ):
                    incident.store_fixture(db, run_id, scenario)
                try:
                    live = incident.live_resources(db, run_id)
                except (KeyError, ValidationError):
                    incident.finish_run(
                        db,
                        run_id,
                        "escalated",
                        "A required live resource is missing or invalid.",
                    )
                    return {}
                if (
                    live.job.job_id != scenario.job.job_id
                    or live.settlement.job_id != scenario.job.job_id
                    or live.file.name != scenario.file_name
                ):
                    incident.finish_run(
                        db,
                        run_id,
                        "escalated",
                        "The live resources do not match the incident job and input file.",
                    )
                    return {}
            scenario = scenario.model_copy(
                update={
                    "job": live.job,
                    "settlement": live.settlement,
                    "control": live.control,
                }
            )
            if live.file.evidence_id != "file-00" or live.file.present:
                current_file = live.file
        settings = db.execute(
            "SELECT policy_json FROM run_settings WHERE run_id=?", (run_id,)
        ).fetchone()
        policy = FaultPolicy.from_saved(settings[0]) if settings else FaultPolicy()
        if telemetry.option("fault") == "missing":
            scenario = scenario.model_copy(update={"file_arrives_on_check": None})
        session = ReadSession(scenario.scenario_id, policy)
        try:
            evidence = investigate(scenario, session, current_file)
        except ReadExhausted as exc:
            incident.save_read_escalation(
                db, run_id, scenario, session.events, str(exc)
            )
            return {}
        return {
            "step": "investigating",
            "evidence_ids": evidence.ids(),
            "evidence_json": evidence.model_dump_json(),
            "read_events": session.events,
        }

    @node
    def analyze(state: State) -> State:
        row = db.execute(
            """SELECT model,prompt_json,policy_json FROM diagnosis_requests
               LEFT JOIN run_settings USING(run_id) WHERE run_id=?
               AND NOT EXISTS (SELECT 1 FROM runs WHERE id=diagnosis_requests.run_id AND status NOT IN ('queued','investigating'))""",
            (state["run_id"],),
        ).fetchone()
        if row is None or "evidence_json" not in state:
            return {}
        evidence = Investigation.model_validate_json(state["evidence_json"])
        try:
            prompt = (
                Prompt.model_validate_json(row["prompt_json"])
                if row["prompt_json"]
                else load_prompt("v1")
            )
            policy = (
                FaultPolicy.from_saved(row["policy_json"])
                if row["policy_json"]
                else FaultPolicy()
            )
            review = model_recovery.diagnose(
                db, state["run_id"], row["model"], evidence, prompt, policy.healing
            )
        except Exception as exc:  # noqa: BLE001 -- provider boundary, fail closed
            # External inference, vector storage and schema validation can all fail.
            # Save a bounded explanation and route to escalation without a proposal.
            return {"review_error": f"{type(exc).__name__}: {str(exc)[:400]}"}
        return {"review_json": review.model_dump_json()}

    @node
    def propose(state: State) -> State:
        run_id = state["run_id"]
        row = db.execute(
            "SELECT status, proposal_id, summary FROM runs WHERE id=?", (run_id,)
        ).fetchone()
        if row is None or row["status"] in ("queued", "investigating"):
            incident.save_investigation(
                db,
                run_id,
                fixture(run_id),
                Investigation.model_validate_json(state["evidence_json"]),
                review=model.ModelReview.model_validate_json(state["review_json"])
                if "review_json" in state
                else None,
                review_error=state.get("review_error"),
                read_events=state.get("read_events"),
            )
            row = db.execute(
                "SELECT status, proposal_id, summary FROM runs WHERE id=?", (run_id,)
            ).fetchone()
        if row["status"] in ("awaiting_approval", "executing", "verifying"):
            return {
                "step": row["status"],
                "diagnosis": row["summary"],
                "proposal_id": row["proposal_id"],
                "route": "review",
            }
        return {
            "step": row["status"],
            "diagnosis": row["summary"],
            "verification_result": row["status"],
            "route": "done",
        }

    @node
    def approval(state: State) -> State:
        row = db.execute(
            "SELECT decision FROM decisions WHERE proposal_id=?",
            (state["proposal_id"],),
        ).fetchone()
        if row is None:
            raise ValueError("Review requires a saved operator decision.")
        return {
            "step": "executing" if row[0] == "approve" else "rejected",
            "route": "execute" if row[0] == "approve" else "done",
        }

    @node
    def execute(state: State) -> State:
        run_id = state["run_id"]
        current = incident.get_run(db, run_id)
        if current["proposal_id"] == state["proposal_id"]:
            if (
                telemetry.option("fault") == "changed"
                and current["status"] == "executing"
            ):
                with db:
                    db.execute(
                        """UPDATE resources SET state_json=json_set(state_json,'$.status','running'),version=version+1
                             WHERE kind='job' AND run_id=? AND NOT EXISTS(SELECT 1 FROM receipts WHERE proposal_id=?)""",
                        (run_id, state["proposal_id"]),
                    )
            incident.execute_approved(db, run_id, state["proposal_id"])
        current = incident.get_run(db, run_id)
        if current["status"] == "escalated":
            return {
                "step": "escalated",
                "route": "done",
                "verification_result": "escalated",
            }
        if current["proposal_id"] != state["proposal_id"]:
            revised = incident.Proposal.model_validate_json(current["proposal_json"])
            return {
                "step": "awaiting_approval",
                "route": "review",
                "proposal_id": current["proposal_id"],
                "diagnosis": current["summary"],
                "evidence_ids": revised.evidence_ids,
            }
        return {"step": "verifying", "route": "execute"}

    @node
    def verify(state: State) -> State:
        incident.verify(db, state["run_id"], state["proposal_id"])
        status = incident.get_run(db, state["run_id"])["status"]
        return {"step": status, "verification_result": status}

    builder = StateGraph(State)
    builder.add_node("investigate", collect)
    builder.add_node("diagnose", analyze)
    builder.add_node("propose", propose)
    builder.add_node("approval", approval)
    builder.add_node("execute", execute)
    builder.add_node("verify", verify)
    builder.add_edge(START, "investigate")
    builder.add_edge("investigate", "diagnose")
    builder.add_edge("diagnose", "propose")
    builder.add_conditional_edges(
        "propose", lambda state: state["route"], {"review": "approval", "done": END}
    )
    builder.add_conditional_edges(
        "approval", lambda state: state["route"], {"execute": "execute", "done": END}
    )
    builder.add_conditional_edges(
        "execute",
        lambda state: state["route"],
        {"review": "approval", "execute": "verify", "done": END},
    )
    builder.add_edge("verify", END)
    return builder.compile(checkpointer=saver, interrupt_before=["approval"])


def checkpoint_path(db: sqlite3.Connection) -> Path:
    app_path = Path(db.execute("PRAGMA database_list").fetchone()["file"])
    location = os.environ.get("CHECKPOINT_DB_PATH")
    path = (
        Path(location)
        if location
        else app_path.with_name(app_path.stem + ".checkpoints.db")
    )
    if not location and app_path.name == "app.db" and not path.exists():
        path = app_path.with_name("checkpoints.db")
    if path.resolve() == app_path.resolve():
        raise ValueError("Choose a separate SQLite file for graph checkpoints.")
    return path


def reconcile_requests(db: sqlite3.Connection) -> None:
    with db:
        # Older versions could mark a queued thread finished before proposing.
        db.execute("""UPDATE workflow_requests SET finished=0 WHERE finished=1 AND run_id IN
                      (SELECT id FROM runs WHERE status IN ('queued','investigating','awaiting_approval','executing','verifying'))""")
        db.execute("""INSERT OR IGNORE INTO workflow_requests(run_id)
                      SELECT id FROM runs WHERE status IN ('awaiting_approval','executing','verifying')""")


def work(db: sqlite3.Connection, run_id: str | None = None) -> list[str]:
    """Resume an existing thread or drain all unfinished requests up to human review."""
    path = checkpoint_path(db)
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    # Only one invocation may advance a thread at a time. SIGKILL releases flock.
    with path.with_suffix(path.suffix + ".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        reconcile_requests(db)
        if run_id is None:
            rows = db.execute(
                """SELECT q.run_id FROM workflow_requests q LEFT JOIN runs ON runs.id=q.run_id
                   WHERE finished=0 ORDER BY coalesce(status='queued',1),q.rowid"""
            ).fetchall()
            ids = [str(row[0]) for row in rows]
        else:
            row = db.execute(
                "SELECT finished FROM workflow_requests WHERE run_id=?", (run_id,)
            ).fetchone()
            if row is None:
                raise ValueError(f"Unknown workflow request {run_id!r}")
            ids = [] if row[0] else [run_id]
        with SqliteSaver.from_conn_string(str(path)) as saver:
            saver.conn.execute("PRAGMA foreign_keys=ON")
            saver.conn.execute("PRAGMA busy_timeout=10000")
            saver.setup()
            graph = build_graph(db, saver)
            for rid in ids:
                with telemetry.observe(db, rid):
                    config: RunnableConfig = {"configurable": {"thread_id": rid}}
                    snapshot = graph.get_state(config)
                    durable = db.execute(
                        """SELECT status,outcome FROM runs LEFT JOIN reports ON reports.run_id=runs.id
                                            WHERE runs.id=?""",
                        (rid,),
                    ).fetchone()
                    restart = False
                    if durable:
                        # A terminal report may have committed ahead of its checkpoint.
                        # A finished checkpoint may also predate a durable queued request.
                        restart = (
                            bool(snapshot.next)
                            and not (
                                durable["status"] == "rejected"
                                and snapshot.next == ("approval",)
                            )
                            if durable["outcome"]
                            else not snapshot.next
                        )

                    def checkpoint(snapshot: Any) -> None:
                        telemetry.emit(
                            "checkpoint",
                            checkpoint_id=(
                                snapshot.config.get("configurable") or {}
                            ).get("checkpoint_id"),
                            next=list(snapshot.next),
                        )

                    resume = bool(snapshot.values and snapshot.next and not restart)
                    if not snapshot.values or restart:
                        interrupt = (
                            telemetry.option("fault") == "interrupt"
                            and not snapshot.values
                        )
                        graph.invoke(
                            {"run_id": rid},
                            config,
                            durability="sync",
                            interrupt_after=["investigate"] if interrupt else None,
                        )
                        snapshot = graph.get_state(config)
                        checkpoint(snapshot)
                        if interrupt and snapshot.next:
                            telemetry.emit(
                                "worker_interrupted", next=list(snapshot.next)
                            )
                            continue
                    while snapshot.next:
                        if snapshot.next == ("approval",):
                            has_decision = db.execute(
                                "SELECT 1 FROM decisions WHERE proposal_id=?",
                                (snapshot.values["proposal_id"],),
                            ).fetchone()
                            if not has_decision:
                                break
                        if resume:
                            telemetry.emit(
                                "checkpoint_resumed", next=list(snapshot.next)
                            )
                            resume = False
                        graph.invoke(None, config, durability="sync")
                        snapshot = graph.get_state(config)
                        checkpoint(snapshot)
                    if not snapshot.next:
                        with db:
                            db.execute(
                                "UPDATE workflow_requests SET finished=1 WHERE run_id=?",
                                (rid,),
                            )
        return ids


class QueueFull(ValueError):
    """The single-worker service has reached its active incident limit."""


def enqueue(
    db: sqlite3.Connection,
    scenario: Scenario,
    *,
    ollama_model: str | None = None,
    prompt_version: PromptVersion = "v1",
    policy: FaultPolicy | None = None,
    creator_id: str | None = None,
    request_key: str | None = None,
    queue_limit: int = 20,
    options: dict[str, Any] | None = None,
) -> str:
    prompt = load_prompt(prompt_version, scenario.runbook_id)
    policy = policy or FaultPolicy()
    run_id = str(uuid4())
    inputs = {
        "scenario_id": scenario.scenario_id,
        "prompt_version": prompt_version,
        **policy.model_dump(),
    }
    if options:
        inputs["options"] = options
        inputs["model"] = ollama_model
    if policy.read_attempts == DEFAULT_READ_ATTEMPTS:
        # Retain the request identity of callers using the server defaults.
        del inputs["read_attempts"]
    if policy.retry_reads is None:
        del inputs["retry_reads"]
    request_hash = hashlib.sha256(
        json.dumps(inputs, sort_keys=True).encode()
    ).hexdigest()
    with db:
        db.execute("BEGIN IMMEDIATE")
        previous = db.execute(
            "SELECT id,request_hash FROM runs WHERE creator_id=? AND request_key=?",
            (creator_id, request_key),
        ).fetchone()
        if previous:
            if previous["request_hash"] != request_hash:
                raise ValueError("Idempotency key already used with different inputs.")
            return str(previous["id"])
        active = db.execute(
            "SELECT count(*) FROM runs WHERE status NOT IN ('resolved','escalated','rejected')"
        ).fetchone()[0]
        if active >= queue_limit:
            raise QueueFull("Incident queue is full.")
        db.execute(
            "INSERT INTO workflow_requests(run_id,scenario_json) VALUES (?,?)",
            (run_id, scenario.model_dump_json()),
        )
        db.execute(
            "INSERT INTO run_settings(run_id,policy_json,prompt_json) VALUES (?,?,?)",
            (run_id, policy.model_dump_json(), prompt.model_dump_json()),
        )
        if ollama_model is not None:
            db.execute(
                "INSERT INTO diagnosis_requests(run_id,model) VALUES (?,?)",
                (run_id, ollama_model),
            )
        db.execute(
            """INSERT INTO runs(id,scenario_id,fixture_version,status,summary,creator_id,request_key,request_hash,config_json)
               VALUES (?,?,?,'queued','',?,?,?,?)""",
            (
                run_id,
                scenario.scenario_id,
                scenario.fixture_version,
                creator_id,
                request_key,
                request_hash,
                json.dumps(
                    {
                        **policy.model_dump(),
                        "prompt_version": prompt.version,
                        "prompt_sha256": prompt.digest,
                        "model": ollama_model,
                        **(options or {}),
                    },
                    sort_keys=True,
                ),
            ),
        )
        incident.store_fixture(db, run_id, scenario)
    created(run_id, scenario.scenario_id)
    return run_id


def start(
    db: sqlite3.Connection,
    scenario: Scenario,
    *,
    ollama_model: str | None = None,
    prompt_version: PromptVersion = "v1",
    policy: FaultPolicy | None = None,
) -> str:
    run_id = enqueue(
        db,
        scenario,
        ollama_model=ollama_model,
        prompt_version=prompt_version,
        policy=policy,
    )
    work(db, run_id)
    return run_id


def decide(
    db: sqlite3.Connection,
    run_id: str,
    proposal_id: str,
    choice: Choice,
    operator: str,
    *,
    defer: bool = False,
    actor_id: str | None = None,
) -> None:
    incident.record_decision(
        db, run_id, proposal_id, choice, operator, actor_id=actor_id
    )
    if not defer:
        work(db, run_id)
