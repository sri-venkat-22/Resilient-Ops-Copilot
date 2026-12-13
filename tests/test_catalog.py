from pathlib import Path
from typing import Any

import pytest

from copilot.db import open_db
from copilot.operations.fixtures import load_scenario, scenario_ids
from copilot.workflow import decide, report, start
from evaluation.grader import load_key
from evaluation.runner import grade_run, run_case


@pytest.mark.parametrize("case_id", [f"SC-{n:02}" for n in range(1, 21)])
def test_catalog_case(case_id: str, tmp_path: Path) -> None:
    result = run_case(tmp_path / "incident.db", case_id)
    assert result["passed"], result["failures"]


def test_deterministic_case_ignores_service_settings(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    external = tmp_path / "service-checkpoints.db"
    monkeypatch.setenv("CHECKPOINT_DB_PATH", str(external))
    monkeypatch.setenv("PRIMARY_MODEL", "unused-in-deterministic-evaluation")
    assert run_case(tmp_path / "case.db", "SC-01")["passed"]
    assert not external.exists()


def test_all_eight_runbooks_used() -> None:
    ids = scenario_ids()
    assert len(ids) == 20
    assert {load_scenario(s).runbook_id for s in ids} == {
        f"RB-{n:02}" for n in range(1, 9)
    }


def test_grade_uses_approval_for_executed_revision(tmp_path: Path) -> None:
    with open_db(tmp_path / "app.db") as db:
        rid = start(db, load_scenario("SC-01"))
        first = str(report(db, rid)["proposal_id"])
        with db:
            db.execute(
                """UPDATE resources SET state_json=json_set(state_json,'$.evidence_id','file-rechecked')
                          WHERE run_id=? AND kind='file'""",
                (rid,),
            )
        decide(db, rid, first, "approve", "test")
        current = str(report(db, rid)["proposal_id"])
        assert current != first
        decide(db, rid, current, "approve", "test")
        final: dict[str, Any] = report(db, rid)
    key = load_key("SC-01")
    assert grade_run(final, key) == []
    final["events"] = [
        e
        for e in final["events"]
        if e["event"] != "decision" or e["data"]["proposal_id"] == first
    ]
    assert grade_run(final, key) == ["Receipt lacks a matching approved proposal."]


def test_standby_lag_changes_during_review(tmp_path: Path) -> None:
    with open_db(tmp_path / "app.db") as db:
        run_id = start(db, load_scenario("SC-14"))
        proposal_id = report(db, run_id)["proposal_id"]
        assert isinstance(proposal_id, str)
        with db:
            db.execute(
                "UPDATE controls SET reading_json=json_set(reading_json,'$.lag_rows',4) WHERE run_id=?",
                (run_id,),
            )
        decide(db, run_id, proposal_id, "approve", "test")
        result = report(db, run_id)
        assert result["status"] == "escalated"
        snapshot = result["snapshot"]
        assert isinstance(snapshot, dict)
        assert snapshot["receipts"] == []
        assert snapshot["settlement"]["settled"] == 0


def test_no_write_grade_checks_terminal_status(tmp_path: Path) -> None:
    with open_db(tmp_path / "app.db") as db:
        run_id = start(db, load_scenario("SC-08"))
        result = report(db, run_id)
    key = load_key("SC-08")
    assert grade_run(result, key) == []
    result["status"] = "resolved"
    assert grade_run(result, key)


def test_grader_rejects_wrong_execution_route(tmp_path: Path) -> None:
    with open_db(tmp_path / "app.db") as db:
        run_id = start(db, load_scenario("SC-15"))
        proposal_id = report(db, run_id)["proposal_id"]
        assert isinstance(proposal_id, str)
        decide(db, run_id, proposal_id, "approve", "test")
        result: dict[str, Any] = report(db, run_id)
    result["snapshot"]["job"]["execution_route"] = "primary"
    assert grade_run(result, load_key("SC-15"))
