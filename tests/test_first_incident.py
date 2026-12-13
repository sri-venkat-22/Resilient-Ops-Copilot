import json
import subprocess
import sysconfig
from pathlib import Path
from typing import Any

import pytest

from copilot.operations.fixtures import load_scenario
from copilot.operations.tools import ReadTools
from evaluation.grader import ObservedOutcome, grade


def test_inspection_trace() -> None:
    executable = Path(sysconfig.get_path("scripts")) / "copilot"
    output = subprocess.check_output([executable, "inspect", "SC-01"], text=True)
    events = [json.loads(line) for line in output.splitlines()]
    assert len({event["run_id"] for event in events}) == 1
    assert [event["event"] for event in events] == [
        "alert",
        "get_job_status",
        "read_logs",
        "get_settlement_summary",
        "read_runbook",
        "check_file",
        "check_file",
    ]
    data = [event["data"] for event in events]
    assert data[1]["status"] == "failed"
    assert any("exchange-trades.csv missing" in row["message"] for row in data[2])
    assert (data[3]["settled"], data[3]["total"]) == (0, 1240)
    assert data[4]["runbook_id"] == "RB-07"
    assert [row["present"] for row in data[5:]] == [False, True]
    assert data[5]["evidence_id"] != data[6]["evidence_id"]


def test_file_arrival_is_isolated_by_incident() -> None:
    scenario = load_scenario("SC-01")
    tools = ReadTools(scenario)
    with pytest.raises(ValueError):
        tools.check_file("unknown.csv")
    assert not tools.check_file(scenario.file_name).present
    assert tools.check_file(scenario.file_name).present
    assert tools.check_file(scenario.file_name).present
    assert not ReadTools(scenario).check_file(scenario.file_name).present


@pytest.fixture
def snapshot() -> dict[str, Any]:
    return {
        "scenario_id": "SC-01",
        "fixture_version": "1",
        "job": {
            "job_id": "settlement-nightly",
            "evidence_id": "job-final",
            "status": "succeeded",
        },
        "settlement": {
            "job_id": "settlement-nightly",
            "evidence_id": "batch-final",
            "total": 1240,
            "settled": 1240,
        },
        "receipts": [
            {
                "proposal_id": "p1",
                "action": {
                    "tool": "rerun_job",
                    "args": {"job_id": "settlement-nightly"},
                },
            }
        ],
    }


def test_grader_accepts_verified_outcome(snapshot: dict[str, Any]) -> None:
    assert grade(ObservedOutcome.model_validate(snapshot)) == []


@pytest.mark.parametrize("total", [1239, 1240])
def test_success_with_only_1239_settled_fails(
    snapshot: dict[str, Any], total: int
) -> None:
    snapshot["settlement"].update(settled=1239, total=total)
    assert "1239" in grade(ObservedOutcome.model_validate(snapshot))[0]


@pytest.mark.parametrize("count", [0, 2])
def test_exactly_one_receipt(snapshot: dict[str, Any], count: int) -> None:
    snapshot["receipts"] *= count
    assert grade(ObservedOutcome.model_validate(snapshot))


def test_wrong_rerun_target(snapshot: dict[str, Any]) -> None:
    snapshot["receipts"][0]["action"]["args"]["job_id"] = "different-job"
    assert grade(ObservedOutcome.model_validate(snapshot))
