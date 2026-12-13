import sqlite3
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from copilot.db import open_db
from copilot.operations.fixtures import load_scenario
from copilot.workflow import decide, enqueue, report, start, work
from evaluation.grader import ObservedOutcome, grade
from evaluation.runner import cli


def test_approved_rerun_survives_concurrent_replay(tmp_path: Path) -> None:
    db = tmp_path / "app.db"
    pending = cli(db, "run", "SC-01")
    assert pending["status"] == "awaiting_approval"
    assert pending["snapshot"]["receipts"] == []
    assert pending["snapshot"]["settlement"]["settled"] == 0
    run_id = pending["run_id"]
    args = ("decide", run_id, "approve", "--proposal", pending["proposal_id"])
    with ThreadPoolExecutor(2) as pool:
        futures = [pool.submit(cli, db, *args) for _ in range(2)]
        first, second = [f.result() for f in futures]
    assert first == second == cli(db, "show", run_id)
    assert first["status"] == "resolved"
    events = [e["event"] for e in first["events"]]
    assert events[-4:] == ["decision", "rerun_job", "verify", "resolved"]
    assert events.count("rerun_job") == 1
    snapshot = ObservedOutcome.model_validate(cli(db, "show", run_id, "--snapshot"))
    assert grade(snapshot) == []


def test_rejection_is_final_and_preserves_batch(tmp_path: Path) -> None:
    db = tmp_path / "app.db"
    pending = cli(db, "run", "SC-01")
    run_id, proposal = pending["run_id"], pending["proposal_id"]
    rejected = cli(db, "decide", run_id, "reject", "--proposal", proposal)
    assert rejected["status"] == "rejected"
    assert rejected["snapshot"] == pending["snapshot"]
    assert cli(db, "decide", run_id, "reject", "--proposal", proposal) == rejected
    with pytest.raises(subprocess.CalledProcessError):
        cli(db, "decide", run_id, "approve", "--proposal", proposal)
    assert cli(db, "show", run_id) == rejected


def test_cross_run_approval_and_stale_file(tmp_path: Path) -> None:
    db_path = tmp_path / "app.db"
    first = cli(db_path, "run", "SC-01")
    other = cli(db_path, "run", "SC-01")
    with pytest.raises(subprocess.CalledProcessError):
        cli(
            db_path,
            "decide",
            first["run_id"],
            "approve",
            "--proposal",
            other["proposal_id"],
        )
    assert cli(db_path, "show", first["run_id"]) == first
    with open_db(db_path) as db:
        # Simulate the previously observed input being withdrawn during review.
        with db:
            db.execute(
                """UPDATE resources SET state_json=json_set(state_json,'$.present',json('false'))
                          WHERE run_id=? AND kind='file'""",
                (first["run_id"],),
            )
        decide(db, first["run_id"], first["proposal_id"], "approve", "test")
    result = cli(db_path, "show", first["run_id"])
    assert result["status"] == "escalated"
    assert result["snapshot"] == first["snapshot"]
    assert cli(db_path, "show", other["run_id"]) == other


def test_partial_settlement_after_write_escalates(tmp_path: Path) -> None:
    db_path = tmp_path / "app.db"
    pending = cli(db_path, "run", "SC-01")
    with open_db(db_path) as db:
        db.execute("""CREATE TRIGGER short_settlement AFTER UPDATE OF state_json ON resources
                      WHEN NEW.kind='settlement'
                      BEGIN UPDATE resources SET state_json=json_set(NEW.state_json,'$.settled',1239),version=version+1
                      WHERE run_id=NEW.run_id AND kind='settlement'; END""")
    args = (
        "decide",
        pending["run_id"],
        "approve",
        "--proposal",
        pending["proposal_id"],
    )
    result = cli(db_path, *args)
    assert result["status"] == "escalated"
    assert result["snapshot"]["settlement"]["settled"] == 1239
    assert len(result["snapshot"]["receipts"]) == 1
    assert cli(db_path, *args) == result


def test_atomic_rollback_before_receipt(tmp_path: Path) -> None:
    db_path = tmp_path / "app.db"
    pending = cli(db_path, "run", "SC-01")
    with open_db(db_path) as db:
        db.execute("""CREATE TRIGGER abort_receipt BEFORE INSERT ON receipts
                      BEGIN SELECT RAISE(ABORT, 'simulated failure'); END""")
        with pytest.raises(sqlite3.IntegrityError):
            decide(db, pending["run_id"], pending["proposal_id"], "approve", "test")
        interrupted = report(db, pending["run_id"])
        assert interrupted["snapshot"] == pending["snapshot"]
        assert interrupted["status"] == "approved"
        db.execute("DROP TRIGGER abort_receipt")
        work(db, pending["run_id"])
        assert report(db, pending["run_id"])["status"] == "resolved"


def test_absent_file_has_no_proposal(tmp_path: Path) -> None:
    scenario = load_scenario("SC-01").model_copy(update={"file_arrives_on_check": None})
    with open_db(tmp_path / "app.db") as db:
        result = report(db, start(db, scenario))
    assert result["status"] == "escalated"
    assert result["proposal_id"] is None


@pytest.mark.parametrize("stage", ["queued", "review", "verification"])
def test_unavailable_batch_escalates_with_readable_report(
    tmp_path: Path, stage: str
) -> None:
    from copilot.incident import execute_approved

    path = tmp_path / "app.db"
    with open_db(path) as db:
        rid = enqueue(db, load_scenario("SC-01"))
        if stage != "queued":
            work(db, rid)
            pid = str(report(db, rid)["proposal_id"])
            decide(db, rid, pid, "approve", "test", defer=True)
            if stage == "verification":
                execute_approved(db, rid, pid)
        with db:
            db.execute(
                "DELETE FROM resources WHERE run_id=? AND kind='settlement'", (rid,)
            )
        work(db, rid)
        assert db.execute(
            "SELECT finished FROM workflow_requests WHERE run_id=?", (rid,)
        ).fetchone()[0]
    result = cli(path, "show", rid)
    assert result["status"] == "escalated"
    assert result["snapshot"]["settlement"] is None
    assert len(result["snapshot"]["receipts"]) == int(stage == "verification")
