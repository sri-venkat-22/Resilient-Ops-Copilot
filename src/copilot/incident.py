"""Single-proposal settlement workflow. All operations affect only the local simulation."""

import hashlib
import json
import sqlite3
import time
from typing import Literal
from uuid import uuid4

from pydantic import ValidationError

from . import telemetry
from .db import local_actor
from .model import ModelReview
from .operations.diagnosis import Diagnosis, Preconditions, diagnose
from .operations.fixtures import FileObservation, Job, Record, Scenario, Settlement
from .operations.investigation import Investigation
from .operations.outcome import Action, ObservedOutcome, Receipt
from .operations.registry import validate_action
from .operations.retries import ReadEvent
from .prompt import Prompt
from .tracing import span, trace_id


class Proposal(Record):
    run_id: str
    revision: int | None = None  # First-revision hashes predate this field.
    action: Action
    runbook_id: str
    evidence_ids: list[str]
    requires: Preconditions

    @property
    def digest(self) -> str:
        encoded = json.dumps(
            self.model_dump(exclude_none=True), sort_keys=True, separators=(",", ":")
        )
        return "sha256:" + hashlib.sha256(encoded.encode()).hexdigest()


Choice = Literal["approve", "reject"]


def _event(db: sqlite3.Connection, run_id: str, event: str, data: object) -> None:
    db.execute(
        "INSERT INTO events(run_id,event,data_json,event_key,kind,trace_id) VALUES (?,?,?,?,?,?)",
        (run_id, event, json.dumps(data), str(uuid4()), event, trace_id(run_id)),
    )


def _save_read_events(
    db: sqlite3.Connection, run_id: str, scenario: Scenario, events: list[ReadEvent]
) -> None:
    _event(
        db,
        run_id,
        "alert",
        {"scenario_id": scenario.scenario_id, "at": scenario.alert_at},
    )
    for event in events:
        _event(db, run_id, event["event"], event["data"])


def _store_resources(
    db: sqlite3.Connection,
    run_id: str,
    job_json: str,
    settlement_json: str,
    file_json: str,
    *,
    existing: bool = False,
) -> None:
    if existing:
        # Persist a simulated file arrival only while the initial reading is current.
        # Jobs, batches and operator-updated readings belong to the live world.
        db.execute(
            """UPDATE resources SET state_json=?, version=version+1
               WHERE run_id=? AND kind='file' AND version=1
               AND json_extract(state_json,'$.evidence_id')='file-00'
               AND json_extract(state_json,'$.name')=json_extract(?,'$.name')
               AND state_json<>?""",
            (file_json, run_id, file_json, file_json),
        )
        return
    file_state = json.loads(file_json)
    file_id = (
        str(file_state.get("name") or file_state.get("evidence_id") or "unknown")
        if isinstance(file_state, dict)
        else "unknown"
    )
    states = [
        ("job", json.loads(job_json)["job_id"], job_json),
        (
            "settlement",
            "settlement:" + json.loads(settlement_json)["job_id"],
            settlement_json,
        ),
        ("file", "file:" + file_id, file_json),
    ]
    db.executemany(
        "INSERT INTO resources(run_id,resource_id,kind,state_json) VALUES (?,?,?,?)",
        [(run_id, resource_id, kind, state) for kind, resource_id, state in states],
    )


def store_fixture(db: sqlite3.Connection, run_id: str, scenario: Scenario) -> None:
    initial = FileObservation(
        evidence_id="file-00", name=scenario.file_name, present=False
    )
    _store_resources(
        db,
        run_id,
        scenario.job.model_dump_json(),
        scenario.settlement.model_dump_json(),
        initial.model_dump_json(),
    )
    if scenario.control:
        db.execute(
            "INSERT INTO resources(run_id,resource_id,kind,state_json) VALUES (?,?,?,?)",
            (
                run_id,
                "control:" + scenario.control.evidence_id,
                "dependency",
                scenario.control.model_dump_json(),
            ),
        )


def _save_report(
    db: sqlite3.Connection, run_id: str, outcome: str, summary: str
) -> None:
    evidence = [
        {"kind": row["event"], "data": json.loads(row["data_json"])}
        for row in db.execute(
            "SELECT event,data_json FROM events WHERE run_id=? ORDER BY id", (run_id,)
        )
    ]
    db.execute(
        """INSERT INTO reports(run_id,outcome,summary,evidence_json,created_at)
           VALUES (?,?,?,?,strftime('%Y-%m-%dT%H:%M:%fZ','now'))
           ON CONFLICT(run_id) DO UPDATE SET outcome=excluded.outcome,
           summary=excluded.summary,evidence_json=excluded.evidence_json,
           created_at=excluded.created_at""",
        (run_id, outcome, summary, json.dumps(evidence)),
    )


def _run_config(db: sqlite3.Connection, run_id: str) -> str | None:
    settings = db.execute(
        "SELECT policy_json,prompt_json FROM run_settings WHERE run_id=?", (run_id,)
    ).fetchone()
    if settings is None:
        return None
    prompt = Prompt.model_validate_json(settings["prompt_json"])
    model_row = db.execute(
        "SELECT model FROM diagnosis_requests WHERE run_id=?", (run_id,)
    ).fetchone()
    saved = db.execute("SELECT config_json FROM runs WHERE id=?", (run_id,)).fetchone()
    config = {
        **(json.loads(saved[0] or "{}") if saved else {}),
        **json.loads(settings["policy_json"]),
        "prompt_version": prompt.version,
        "prompt_sha256": prompt.digest,
        "model": model_row["model"] if model_row else None,
    }
    return json.dumps(config, sort_keys=True)


def save_read_escalation(
    db: sqlite3.Connection,
    run_id: str,
    scenario: Scenario,
    events: list[ReadEvent],
    reason: str,
) -> None:
    # Initialize the untouched mock resources independently of the evidence collected.
    latest_file = next(
        (e["data"] for e in reversed(events) if e["event"] == "check_file"), None
    )
    with db:
        updated = db.execute(
            """UPDATE runs SET status='escalated',summary=?,config_json=?,
               updated_at=strftime('%Y-%m-%dT%H:%M:%fZ','now') WHERE id=?""",
            (reason, _run_config(db, run_id), run_id),
        ).rowcount
        if not updated:
            db.execute(
                """INSERT INTO runs(id,scenario_id,fixture_version,status,summary,config_json)
                   VALUES (?,?,?,'escalated',?,?)""",
                (
                    run_id,
                    scenario.scenario_id,
                    scenario.fixture_version,
                    reason,
                    _run_config(db, run_id),
                ),
            )
        _store_resources(
            db,
            run_id,
            scenario.job.model_dump_json(),
            scenario.settlement.model_dump_json(),
            json.dumps(
                latest_file
                or {
                    "evidence_id": "file-00",
                    "name": scenario.file_name,
                    "present": False,
                }
            ),
            existing=bool(updated),
        )
        _save_read_events(db, run_id, scenario, events)
        _event(db, run_id, "escalated", {"summary": reason, "proposal_id": None})
        _save_report(db, run_id, "escalated", reason)


def save_investigation(
    db: sqlite3.Connection,
    run_id: str,
    scenario: Scenario,
    evidence: Investigation,
    *,
    review: ModelReview | None = None,
    review_error: str | None = None,
    read_events: list[ReadEvent] | None = None,
) -> None:
    state = Preconditions(
        job=evidence.job,
        settlement=evidence.settlement,
        file=evidence.file_checks[-1],
        control=evidence.control,
    )
    proposal = None
    diagnosis = diagnose(evidence.runbook.runbook_id, state)
    if review is not None:
        expected = (
            diagnosis.action.tool
            if diagnosis.action
            else ("resolved" if diagnosis.status == "resolved" else "escalate")
        )
        if (
            review.findings.recommendation != expected
            or review.findings.runbook_id != scenario.runbook_id
            or not set(review.findings.evidence_ids) <= set(evidence.ids())
        ):
            review_error = (
                "Model recommendation differs from the verified runbook prerequisites."
            )
        else:
            summary = review.summary
            if diagnosis.status == "escalated":
                summary = f"{summary} {diagnosis.summary}"
            diagnosis = diagnosis.model_copy(update={"summary": summary})
    if review_error is not None:
        if diagnosis.status == "escalated":
            review_error = f"{review_error} {diagnosis.summary}"
        diagnosis = Diagnosis(
            status="escalated", summary="Model diagnosis withheld. " + review_error
        )
    status, summary = diagnosis.status, diagnosis.summary
    if evidence.runbook.runbook_id != scenario.runbook_id:
        raise ValueError("Runbook does not belong to this fixture.")
    if diagnosis.action is not None:
        proposal = Proposal(
            run_id=run_id,
            action=diagnosis.action,
            runbook_id=evidence.runbook.runbook_id,
            evidence_ids=review.findings.evidence_ids
            if review
            else [
                state.job.evidence_id,
                *(entry.evidence_id for entry in evidence.logs),
                state.file.evidence_id,
                state.settlement.evidence_id,
                *([state.control.evidence_id] if state.control else []),
            ],
            requires=state,
        )
    with db:
        run_values = (
            status,
            summary,
            proposal.digest if proposal else None,
            proposal.model_dump_json() if proposal else None,
            _run_config(db, run_id),
            run_id,
        )
        updated = db.execute(
            """UPDATE runs SET status=?,summary=?,proposal_id=?,proposal_json=?,config_json=?,
               updated_at=strftime('%Y-%m-%dT%H:%M:%fZ','now') WHERE id=?""",
            run_values,
        ).rowcount
        if not updated:
            db.execute(
                """INSERT INTO runs
                   (id,scenario_id,fixture_version,status,summary,proposal_id,proposal_json,config_json)
                   VALUES (?,?,?,?,?,?,?,?)""",
                (
                    run_id,
                    scenario.scenario_id,
                    scenario.fixture_version,
                    status,
                    summary,
                    proposal.digest if proposal else None,
                    proposal.model_dump_json() if proposal else None,
                    _run_config(db, run_id),
                ),
            )
        if proposal is not None:
            _insert_proposal(db, proposal)
        _store_resources(
            db,
            run_id,
            state.job.model_dump_json(),
            state.settlement.model_dump_json(),
            state.file.model_dump_json(),
            existing=bool(updated),
        )
        if not updated and state.control is not None:
            db.execute(
                "INSERT OR IGNORE INTO resources(run_id,resource_id,kind,state_json) VALUES (?,?,?,?)",
                (
                    run_id,
                    "control:" + state.control.evidence_id,
                    "dependency",
                    state.control.model_dump_json(),
                ),
            )
        if status == "resolved":
            try:
                live = live_resources(db, run_id)
                confirmed = (
                    diagnose(evidence.runbook.runbook_id, live).status == "resolved"
                )
            except (KeyError, ValidationError):
                confirmed = False
            if not confirmed:
                status, summary = (
                    "escalated",
                    "Live job and ledger no longer confirm settlement.",
                )
                db.execute(
                    "UPDATE runs SET status=?,summary=? WHERE id=?",
                    (status, summary, run_id),
                )
        if read_events is None:  # A checkpoint from before per-attempt tracing.
            for event, data in evidence.events(scenario):
                _event(db, run_id, event, data)
        else:
            _save_read_events(db, run_id, scenario, read_events)
        for attempt in db.execute(
            "SELECT stage,model,outcome,circuit,detail FROM model_attempts WHERE run_id=? ORDER BY rowid",
            (run_id,),
        ):
            _event(db, run_id, "model_attempt", dict(attempt))
        if review is not None:
            _event(db, run_id, "model_diagnosis", review.model_dump())
            # Link the independent runbook check even if the worker resumed
            # between diagnosis and proposal creation.
            db.execute(
                """UPDATE llm_exchanges SET payload=json_set(payload,'$.runbook_validation',json(?))
                WHERE run_id=? AND stage IN (SELECT stage FROM model_attempts WHERE run_id=? AND outcome='ok')""",
                (
                    json.dumps(
                        {
                            "passed": review_error is None,
                            "reason": review_error,
                            "runbook": scenario.runbook_id,
                        }
                    ),
                    run_id,
                    run_id,
                ),
            )
        if review_error is not None:
            _event(db, run_id, "diagnosis_error", {"reason": review_error})
        _event(
            db,
            run_id,
            status,
            {
                "summary": summary,
                "proposal_id": proposal.digest if proposal else None,
                "runbook_id": evidence.runbook.runbook_id,
                "evidence_ids": proposal.evidence_ids if proposal else evidence.ids(),
            },
        )
        if status in ("resolved", "escalated"):
            _save_report(db, run_id, status, summary)


def _insert_proposal(db: sqlite3.Connection, proposal: Proposal) -> None:
    validate_action(proposal.action.tool, proposal.action.args)
    db.execute(
        """INSERT INTO proposals
           (id,run_id,revision,tool,args_json,preconditions_json,evidence_json,runbook_id,plan_hash)
           VALUES (?,?,?,?,?,?,?,?,?)""",
        (
            proposal.digest,
            proposal.run_id,
            proposal.revision or 1,
            proposal.action.tool,
            json.dumps(proposal.action.args, sort_keys=True),
            proposal.requires.model_dump_json(),
            json.dumps(proposal.evidence_ids),
            proposal.runbook_id,
            proposal.digest,
        ),
    )


def get_run(db: sqlite3.Connection, run_id: str) -> sqlite3.Row:
    row: sqlite3.Row | None = db.execute(
        "SELECT * FROM runs WHERE id=?", (run_id,)
    ).fetchone()
    if row is None:
        raise ValueError(f"Unknown run {run_id!r}")
    return row


def live_resources(db: sqlite3.Connection, run_id: str) -> Preconditions:
    rows = {
        row["kind"]: row["state_json"]
        for row in db.execute(
            "SELECT kind,state_json FROM resources WHERE run_id=?", (run_id,)
        )
    }
    return Preconditions(
        control=json.loads(rows["dependency"]) if "dependency" in rows else None,
        job=Job.model_validate_json(rows["job"]),
        settlement=Settlement.model_validate_json(rows["settlement"]),
        file=FileObservation.model_validate_json(rows["file"]),
    )


def _snapshot(db: sqlite3.Connection, run: sqlite3.Row) -> dict[str, object]:
    resources = {
        row["kind"]: row["state_json"]
        for row in db.execute(
            "SELECT kind,state_json FROM resources WHERE run_id=? AND kind IN ('job','settlement')",
            (run["id"],),
        )
    }
    rows = db.execute(
        "SELECT * FROM receipts WHERE proposal_id=?", (run["proposal_id"],)
    )

    def reading(kind: str, schema: type[Record]) -> dict[str, object] | None:
        try:
            return schema.model_validate_json(resources[kind]).model_dump()
        except (KeyError, ValidationError):
            return None

    return {
        "scenario_id": run["scenario_id"],
        "fixture_version": run["fixture_version"],
        "job": reading("job", Job),
        "settlement": reading("settlement", Settlement),
        "receipts": [
            {
                "proposal_id": row["proposal_id"],
                "action": json.loads(row["action_json"]),
            }
            for row in rows
        ],
    }


def _reviewed_proposal(
    db: sqlite3.Connection, run: sqlite3.Row, proposal_id: str
) -> Proposal:
    if run["proposal_id"] != proposal_id:
        raise ValueError("Proposal does not match the reviewed run.")
    proposal = Proposal.model_validate_json(run["proposal_json"])
    if proposal.digest != proposal_id or proposal.run_id != run["id"]:
        raise ValueError("Proposal changed since review.")
    row = db.execute(
        "SELECT * FROM proposals WHERE id=? AND run_id=?", (proposal_id, run["id"])
    ).fetchone()
    if (
        row is None
        or row["plan_hash"] != proposal.digest
        or row["tool"] != proposal.action.tool
        or row["revision"] != (proposal.revision or 1)
        or row["runbook_id"] != proposal.runbook_id
        or json.loads(row["args_json"]) != proposal.action.args
        or Preconditions.model_validate_json(row["preconditions_json"])
        != proposal.requires
        or json.loads(row["evidence_json"]) != proposal.evidence_ids
    ):
        raise ValueError("Stored plan differs from the reviewed proposal.")
    validate_action(proposal.action.tool, proposal.action.args)
    return proposal


def finish_run(db: sqlite3.Connection, run_id: str, status: str, summary: str) -> None:
    db.execute(
        """UPDATE runs SET status=?,summary=?,
           updated_at=strftime('%Y-%m-%dT%H:%M:%fZ','now') WHERE id=?""",
        (status, summary, run_id),
    )
    _event(db, run_id, status, {"summary": summary})
    _save_report(db, run_id, status, summary)


def expire_investigation(db: sqlite3.Connection, rid: str) -> None:
    with db:
        db.execute("BEGIN IMMEDIATE")
        row = get_run(db, rid)
        if row["status"] in ("queued", "investigating"):
            finish_run(
                db,
                rid,
                "escalated",
                "Worker deadline exceeded during investigation. Review the last tool or model attempt before retrying.",
            )
            db.execute("UPDATE workflow_requests SET finished=1 WHERE run_id=?", (rid,))


def execute_approved(
    db: sqlite3.Connection, run_id: str, proposal_id: str
) -> dict[str, object] | None:
    """Return the durable result, replaying a receipt without repeating its write."""
    with db:
        db.execute("BEGIN IMMEDIATE")
        receipt = db.execute(
            "SELECT result_json FROM receipts JOIN proposals ON id=proposal_id WHERE proposal_id=? AND run_id=?",
            (proposal_id, run_id),
        ).fetchone()
        if receipt is not None:
            saved_result: dict[str, object] = json.loads(receipt["result_json"])
            return saved_result
        run = get_run(db, run_id)
        proposal = _reviewed_proposal(db, run, proposal_id)
        decision = db.execute(
            "SELECT decision,plan_hash FROM decisions WHERE proposal_id=?",
            (proposal_id,),
        ).fetchone()
        if run["status"] == "escalated":
            return None  # Replay after a failed prerequisites check committed.
        if (
            run["status"] not in ("awaiting_approval", "executing")
            or decision is None
            or decision["decision"] != "approve"
            or decision["plan_hash"] != proposal.digest
        ):
            raise ValueError("Execution requires a current approved proposal.")
        try:
            state = live_resources(db, run_id)
        except (KeyError, ValidationError):
            finish_run(
                db,
                run_id,
                "escalated",
                "A required live resource is missing or invalid.",
            )
            return None
        telemetry.emit(
            "prerequisites_checked",
            passed=state == proposal.requires,
            proposal_id=proposal_id,
        )
        if state != proposal.requires:
            _event(db, run_id, "prerequisites_changed", state.model_dump())
            updated = diagnose(proposal.runbook_id, state)
            if (
                updated.action
                and state.file.name == proposal.requires.file.name
                and state.job.job_id
                == state.settlement.job_id
                == proposal.requires.job.job_id
            ):
                observed = [
                    state.job.evidence_id,
                    state.file.evidence_id,
                    state.settlement.evidence_id,
                ]
                if state.control:
                    observed.append(state.control.evidence_id)
                revised = Proposal(
                    run_id=run_id,
                    revision=(proposal.revision or 1) + 1,
                    action=updated.action,
                    runbook_id=proposal.runbook_id,
                    evidence_ids=observed,
                    requires=state,
                )
                _insert_proposal(db, revised)
                db.execute(
                    """UPDATE runs SET status='awaiting_approval', summary=?, proposal_id=?, proposal_json=?,
                              updated_at=strftime('%Y-%m-%dT%H:%M:%fZ','now') WHERE id=?""",
                    (
                        updated.summary,
                        revised.digest,
                        revised.model_dump_json(),
                        run_id,
                    ),
                )
                _event(
                    db,
                    run_id,
                    "awaiting_approval",
                    {"proposal_id": revised.digest, "summary": updated.summary},
                )
                return None
            finish_run(
                db,
                run_id,
                "escalated",
                "Live prerequisites changed after review. Rerun withheld.",
            )
            return None
        if diagnose(proposal.runbook_id, state).action != proposal.action:
            finish_run(
                db,
                run_id,
                "escalated",
                "The reviewed action does not satisfy the runbook.",
            )
            return None
        db.execute(
            """UPDATE runs SET status='executing',
               updated_at=strftime('%Y-%m-%dT%H:%M:%fZ','now') WHERE id=?""",
            (run_id,),
        )
        # Record the write and its measurement in the receipt transaction.
        # A replay returns the receipt above without emitting another tool call.
        with span(proposal.action.tool, "TOOL", attempt=1):
            started = time.monotonic()
            result = _commit_action(db, run_id, proposal, state)
            audit: dict[str, object] = {
                "proposal_id": proposal.digest,
                **proposal.action.args,
            }
            if telemetry.option("console"):
                audit.update(
                    tool=proposal.action.tool,
                    argument=proposal.action.args,
                    output=result,
                    attempt=1,
                    outcome="ok",
                    duration_ms=(time.monotonic() - started) * 1000,
                    span_id=telemetry.active_span(),
                )
            _event(db, run_id, proposal.action.tool, audit)
        db.execute(
            "UPDATE runs SET status='verifying', updated_at=strftime('%Y-%m-%dT%H:%M:%fZ','now') WHERE id=?",
            (run_id,),
        )
    return result


def _commit_action(
    db: sqlite3.Connection, run_id: str, proposal: Proposal, state: Preconditions
) -> dict[str, object]:
    action = proposal.action
    updates: dict[str, object] = {"status": "succeeded", "evidence_id": "job-final"}
    previously_committed = 0
    if action.tool == "resume_batch":
        previously_committed = int(action.args["after_row"])
        updates["resumed_after"] = previously_committed
    elif action.tool == "rerun_on_standby":
        updates["execution_route"] = action.args["route"]
    job = state.job.model_copy(update=updates)
    posted = state.settlement.total - previously_committed
    if telemetry.option("fault") == "incomplete":
        posted = max(0, posted - 1)
    batch = state.settlement.model_copy(
        update={
            "settled": state.settlement.settled + posted,
            "evidence_id": "batch-final",
        }
    )
    result: dict[str, object] = {
        "job": job.model_dump(),
        "settlement": batch.model_dump(),
    }
    validate_action(action.tool, action.args).output_schema.model_validate(result)
    for kind, state_json in (
        ("job", job.model_dump_json()),
        ("settlement", batch.model_dump_json()),
    ):
        db.execute(
            "UPDATE resources SET state_json=?,version=version+1 WHERE run_id=? AND kind=?",
            (state_json, run_id, kind),
        )
    db.execute(
        "INSERT INTO receipts(proposal_id,action_json,result_json) VALUES (?,?,?)",
        (
            proposal.digest,
            proposal.action.model_dump_json(),
            json.dumps(result, sort_keys=True),
        ),
    )
    return result


def verify(db: sqlite3.Connection, run_id: str, proposal_id: str) -> None:
    with db:
        db.execute("BEGIN IMMEDIATE")
        run = get_run(db, run_id)
        if run["status"] not in ("awaiting_approval", "executing", "verifying"):
            return  # Replay after the terminal report committed.
        proposal = _reviewed_proposal(db, run, proposal_id)
        db.execute(
            """UPDATE runs SET status='verifying',
               updated_at=strftime('%Y-%m-%dT%H:%M:%fZ','now') WHERE id=?""",
            (run_id,),
        )
        try:
            observed = ObservedOutcome.model_validate(_snapshot(db, run))
        except ValidationError:
            finish_run(
                db,
                run_id,
                "escalated",
                "Verification could not read the job, settlement or receipt.",
            )
            return
        expected = proposal.requires.settlement.total
        action = proposal.action
        boundary = action.args.get("after_row")
        _event(db, run_id, "verify", observed.model_dump())
        if (
            observed.job.status == "succeeded"
            and observed.job.job_id == action.args["job_id"]
            and observed.job.execution_route == action.args.get("route")
            and observed.job.resumed_after == (int(boundary) if boundary else None)
            and observed.settlement.job_id == observed.job.job_id
            and observed.settlement.settled == observed.settlement.total == expected
            and observed.receipts == [Receipt(proposal_id=proposal_id, action=action)]
        ):
            finish_run(
                db,
                run_id,
                "resolved",
                f"Verified all {expected:,} trades settled after one approved {action.tool} action.",
            )
        else:
            finish_run(
                db,
                run_id,
                "escalated",
                "Post-rerun verification failed. Review the recorded state and receipt.",
            )


def record_decision(
    db: sqlite3.Connection,
    run_id: str,
    proposal_id: str,
    choice: Choice,
    operator: str,
    *,
    plan_hash: str | None = None,
    actor_id: str | None = None,
) -> None:
    if choice not in ("approve", "reject"):
        raise ValueError("Expected approve or reject")
    with db:
        # Acquire the write lock before reading. Concurrent decisions see the winner's commit.
        db.execute("BEGIN IMMEDIATE")
        run = get_run(db, run_id)
        _reviewed_proposal(db, run, proposal_id)
        if plan_hash is not None and plan_hash != proposal_id:
            raise ValueError("Plan hash differs from the current revision.")
        previous = db.execute(
            "SELECT decision,actor_id FROM decisions WHERE proposal_id=?",
            (proposal_id,),
        ).fetchone()
        if previous is not None:
            if previous["decision"] != choice or (
                actor_id is not None and previous["actor_id"] != actor_id
            ):
                raise ValueError(
                    "Conflicting decision. This proposal already has a final decision."
                )
            return
        if run["status"] != "awaiting_approval":
            raise ValueError("Run is not awaiting approval.")
        db.execute(
            """INSERT INTO workflow_requests(run_id,finished) VALUES (?,0)
                      ON CONFLICT(run_id) DO UPDATE SET finished=0""",
            (run_id,),
        )
        if actor_id is None:
            actor_id = local_actor(db, operator)
        db.execute(
            """INSERT INTO decisions
               (proposal_id,choice,operator,actor_id,decision,plan_hash)
               VALUES (?,?,?,?,?,?)""",
            (
                proposal_id,
                choice,
                operator,
                actor_id,
                choice,
                run["proposal_id"],
            ),
        )
        _event(
            db,
            run_id,
            "decision",
            {"proposal_id": proposal_id, "choice": choice, "operator": operator},
        )
        if choice == "approve":
            db.execute(
                "UPDATE runs SET status='executing',updated_at=strftime('%Y-%m-%dT%H:%M:%fZ','now') WHERE id=?",
                (run_id,),
            )
        if choice == "reject":
            finish_run(
                db,
                run_id,
                "rejected",
                "Operator rejected the proposed rerun. The batch remains pending.",
            )


def report(db: sqlite3.Connection, run_id: str) -> dict[str, object]:
    with db:
        # Keep state, receipts and timeline on the same SQLite snapshot.
        db.execute("BEGIN")
        run = get_run(db, run_id)
        events = db.execute(
            "SELECT event, data_json, at FROM events WHERE run_id=? ORDER BY id",
            (run_id,),
        )
        status, summary = run["status"], run["summary"]
        if status == "verifying":
            summary = "Rerun committed. Verification pending."
        if status in ("awaiting_approval", "executing"):
            row = db.execute(
                "SELECT r.proposal_id FROM decisions d LEFT JOIN receipts r USING(proposal_id) WHERE d.proposal_id=?",
                (run["proposal_id"],),
            ).fetchone()
            if row is not None:
                status, summary = (
                    ("verifying", "Rerun committed. Verification pending.")
                    if row[0]
                    else ("approved", "Decision saved. Execution pending.")
                )
        settings = db.execute(
            "SELECT * FROM run_settings WHERE run_id=?", (run_id,)
        ).fetchone()
        config = None
        if settings:
            prompt = Prompt.model_validate_json(settings["prompt_json"])
            config = {
                **json.loads(settings["policy_json"]),
                "prompt_version": prompt.version,
                "prompt_sha256": prompt.digest,
            }
        return {
            "config": config,
            "run_id": run_id,
            "status": status,
            "summary": summary,
            "proposal_id": run["proposal_id"],
            "proposal": json.loads(run["proposal_json"])
            if run["proposal_json"]
            else None,
            "snapshot": _snapshot(db, run),
            "events": [
                {
                    "event": row["event"],
                    "data": json.loads(row["data_json"]),
                    "at": row["at"],
                }
                for row in events
            ],
        }
