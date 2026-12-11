"""Offline grader for observed simulation state and committed action receipts."""

import argparse
import json
import os
import re
from pathlib import Path

from pydantic import ValidationError

from copilot.operations.fixtures import Record
from copilot.operations.outcome import Action, ObservedOutcome, Receipt

__all__ = ["Action", "AnswerKey", "ObservedOutcome", "Receipt", "grade", "main"]


class AnswerKey(Record):
    scenario_id: str
    fixture_version: str
    job_id: str
    required_status: str
    expected_trades: int
    expected_settled: int
    terminal_status: str
    runbook_id: str
    expected_action: Action | None


def key_directory() -> Path:
    return Path(
        os.getenv("EVALUATION_KEYS_PATH", Path(__file__).with_name("ground_truth"))
    )


def load_key(scenario_id: str) -> AnswerKey:
    if not re.fullmatch(r"SC-[0-9]{2}", scenario_id):
        raise ValueError("Invalid scenario ID")
    path = key_directory() / f"{scenario_id}.json"
    return AnswerKey.model_validate_json(path.read_bytes())


def grade(observed: ObservedOutcome) -> list[str]:
    try:
        key = load_key(observed.scenario_id)
    except (ValueError, FileNotFoundError):
        return ["No valid answer key for this scenario."]
    return grade_snapshot(observed, key)


def grade_snapshot(observed: ObservedOutcome, key: AnswerKey) -> list[str]:
    if (observed.scenario_id, observed.fixture_version) != (
        key.scenario_id,
        key.fixture_version,
    ):
        return ["No matching scenario and fixture version in the grader."]
    failures = []
    if observed.job.job_id != key.job_id or observed.job.status != key.required_status:
        failures.append(f"Expected {key.job_id} to be {key.required_status}.")
    batch = observed.settlement
    if batch.job_id != key.job_id:
        failures.append("Settlement summary belongs to a different job.")
    if (batch.settled, batch.total) != (key.expected_settled, key.expected_trades):
        failures.append(
            f"Expected {key.expected_settled} of {key.expected_trades} trades settled, "
            f"observed {batch.settled} of {batch.total}."
        )
    action = key.expected_action
    actions = [action] if action else []
    if [receipt.action for receipt in observed.receipts] != actions:
        failures.append("Committed actions differ from the expected sequence.")
    route = action.args.get("route") if action else None
    boundary = action.args.get("after_row") if action else None
    if observed.job.execution_route != route:
        failures.append("Job executed on the wrong route.")
    if observed.job.resumed_after != (int(boundary) if boundary is not None else None):
        failures.append("Job resumed at the wrong posting boundary.")
    return failures


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path)
    args = parser.parse_args()
    try:
        observed = ObservedOutcome.model_validate_json(args.snapshot.read_bytes())
    except (OSError, ValidationError) as exc:
        parser.exit(2, f"Invalid observation: {exc}\n")
    failures = grade(observed)
    print(json.dumps({"passed": not failures, "failures": failures}))
    return int(bool(failures))


if __name__ == "__main__":
    raise SystemExit(main())
