from pathlib import Path
from typing import Any
from unittest.mock import Mock

import pytest
from pydantic import ValidationError

from copilot.db import open_db
from copilot.model import build_context
from copilot.operations.fixtures import load_scenario
from copilot.operations.investigation import investigate
from copilot.operations.retries import FaultPolicy, ReadSession
from copilot.prompt import load_prompt
from copilot.workflow import report, start, work


def test_prompt_versions_use_the_selected_text_in_budget() -> None:
    evidence = investigate(load_scenario("SC-01"))
    v1, v2 = load_prompt("v1"), load_prompt("v2")
    assert v1.digest != v2.digest
    for prompt in (v1, v2):
        context = build_context(evidence, [], prompt)
        assert (
            context.bound
            == len(context.content.encode()) + len(prompt.system.encode()) + 128
        )


@pytest.mark.parametrize("rate", [-0.01, 1.01, float("nan"), float("inf")])
def test_invalid_fault_rates(rate: float) -> None:
    with pytest.raises(ValidationError):
        FaultPolicy(fault_rate=rate)


def test_seed_replays_without_advancing_file_on_timeout(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("copilot.operations.retries.time.sleep", lambda _: None)
    scenario = load_scenario("SC-01")
    policy = FaultPolicy(seed=16, fault_rate=0.3)
    first, replay = ReadSession("SC-01", policy), ReadSession("SC-01", policy)
    result = investigate(scenario, first)
    assert investigate(scenario, replay) == result
    assert first.events == replay.events
    assert [(f.evidence_id, f.present) for f in result.file_checks] == [
        ("file-01", False),
        ("file-02", True),
    ]
    attempts: list[Any] = [
        e["data"] for e in first.events if e["event"] == "tool_attempt"
    ]
    assert [
        a["outcome"] for a in attempts if (a["tool"], a["call"]) == ("check_file", 2)
    ] == ["timeout", "ok"]


@pytest.mark.parametrize(
    ("healing", "delays"), [(True, [0.5, 1.0, 2.0, 2.0, 2.0]), (False, [])]
)
def test_exhaustion_before_first_observation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, healing: bool, delays: list[float]
) -> None:
    waits = Mock()
    monkeypatch.setattr("copilot.operations.retries.time.sleep", waits)
    with open_db(tmp_path / "app.db") as db:
        rid = start(
            db,
            load_scenario("SC-01"),
            policy=FaultPolicy(fault_rate=1, healing=healing),
        )
        result: dict[str, Any] = report(db, rid)
        work(db, rid)
        assert report(db, rid) == result
    assert [c.args[0] for c in waits.call_args_list] == delays
    assert result["status"] == "escalated" and result["proposal"] is None
    assert result["snapshot"]["settlement"]["settled"] == 0
    assert result["snapshot"]["receipts"] == []
    assert [e["event"] for e in result["events"]] == [
        "alert",
        *(["tool_attempt"] * (1 + len(delays))),
        "escalated",
    ]


def test_contract_error_is_not_retried() -> None:
    def invalid(name: str) -> str:
        raise ValueError(name)

    session = ReadSession("SC-01", FaultPolicy())
    with pytest.raises(ValueError, match="unknown"):
        session.read(invalid, "unknown")
    assert session.events == []


def test_replay_uses_original_read_budget(monkeypatch: pytest.MonkeyPatch) -> None:
    from copilot.operations.retries import ReadExhausted

    monkeypatch.setattr("copilot.operations.retries.time.sleep", lambda _: None)
    original = FaultPolicy.from_saved(
        '{"seed": 42, "fault_rate": 0.3, "healing": true}'
    )
    case = load_scenario("SC-03")
    with pytest.raises(ReadExhausted, match="3-attempt"):
        investigate(case, ReadSession(case.scenario_id, original))
    current = FaultPolicy(seed=original.seed, fault_rate=original.fault_rate)
    reads = ReadSession(case.scenario_id, current)
    result = investigate(case, reads)
    assert result.settlement == case.settlement
    assert FaultPolicy.from_saved(current.model_dump_json()) == current


def test_read_budget_survives_restart_and_is_independent_of_model_recovery() -> None:
    old = FaultPolicy.from_saved('{"healing":false,"read_attempts":6}')
    assert old.read_limit == 1
    assert FaultPolicy(healing=True, retry_reads=False).read_limit == 1
    independent = FaultPolicy(healing=False, retry_reads=True, read_attempts=4)
    assert FaultPolicy.from_saved(independent.model_dump_json()).read_limit == 4
    with pytest.raises(ValidationError):
        FaultPolicy.model_validate({"retry_reads": "false"})


def test_transient_retries_cannot_invoke_writes_or_swallow_invalid_data() -> None:
    session = ReadSession("SC-01", FaultPolicy(healing=False, retry_reads=True))
    write = Mock(__name__="rerun_job")
    with pytest.raises(ValueError, match="Unregistered read"):
        session.read(write, "job")
    write.assert_not_called()
    bad = Mock(__name__="get_job_status", return_value={"status": "unknown"})
    with pytest.raises(ValidationError):
        session.read(bad, "job")
    bad.assert_called_once()
    assert not session.events
