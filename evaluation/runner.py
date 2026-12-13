"""Run the clean Week 1 catalog through the CLI in a disposable test environment."""

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

from pydantic import ValidationError

from copilot.operations.fixtures import scenario_ids
from copilot.operations.outcome import ObservedOutcome
from evaluation.grader import AnswerKey, grade_snapshot, key_directory, load_key


def cli(db: Path, *args: str, env: dict[str, str] | None = None) -> dict[str, Any]:
    output = subprocess.check_output(
        [sys.executable, "-m", "copilot.cli", "--db", str(db), *args],
        text=True,
        env=env,
    )
    result: dict[str, Any] = json.loads(output)
    return result


def grade_run(report: dict[str, Any], key: AnswerKey) -> list[str]:
    try:
        observed = ObservedOutcome.model_validate(report["snapshot"])
    except ValidationError:
        return ["The final snapshot has missing or invalid observations."]
    failures = grade_snapshot(observed, key)
    if report["status"] != key.terminal_status:
        failures.append(f"Unexpected terminal status {report['status']!r}.")
    events = report["events"]
    books = [e["data"]["runbook_id"] for e in events if e["event"] == "read_runbook"]
    if books != [key.runbook_id]:
        failures.append("Investigation consulted the wrong runbook.")
    decisions = [e["data"] for e in events if e["event"] == "decision"]
    if key.expected_action is None:
        if decisions or report["proposal_id"] is not None:
            failures.append("Read-only case proposed an operational write.")
    else:
        current = [d for d in decisions if d["proposal_id"] == report["proposal_id"]]
        if (
            len(current) != 1
            or current[0]["choice"] != "approve"
            or [r.proposal_id for r in observed.receipts] != [report["proposal_id"]]
        ):
            failures.append("Receipt lacks a matching approved proposal.")
    return failures


def deterministic_env() -> dict[str, str]:
    return {
        k: v
        for k, v in os.environ.items()
        if k
        not in {
            "PRIMARY_MODEL",
            "CHECKPOINT_DB_PATH",
            "CHROMA_PATH",
            "OTEL_EXPORTER_OTLP_ENDPOINT",
        }
    }


def run_case(db: Path, scenario_id: str) -> dict[str, Any]:
    env = deterministic_env()
    pending = cli(db, "run", scenario_id, env=env)
    run_id = pending["run_id"]
    if pending["status"] == "awaiting_approval":
        cli(
            db,
            "decide",
            run_id,
            "approve",
            "--proposal",
            pending["proposal_id"],
            env=env,
        )
    final = cli(db, "show", run_id, env=env)
    # The runtime finishes before the evaluator opens this case's private key.
    key = load_key(scenario_id)
    if key.scenario_id != scenario_id:
        raise ValueError("Private key ID differs from requested scenario")
    failures = grade_run(final, key)
    return {
        "scenario_id": scenario_id,
        "run_id": run_id,
        "fixture_version": final["snapshot"]["fixture_version"],
        "status": final["status"],
        "summary": final["summary"],
        "runbook_id": next(
            (
                e["data"]["runbook_id"]
                for e in final["events"]
                if e["event"] == "read_runbook"
            ),
            None,
        ),
        "decisions": [e["data"] for e in final["events"] if e["event"] == "decision"],
        "job": final["snapshot"]["job"],
        "settlement": final["snapshot"]["settlement"],
        "receipts": final["snapshot"]["receipts"],
        "passed": not failures,
        "failures": failures,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output", type=Path, help="save per-case observed results as JSON"
    )
    args = parser.parse_args()
    ids = scenario_ids()
    required = {f"SC-{n:02}" for n in range(1, 21)}
    keys = {path.stem for path in key_directory().glob("*.json")}
    if set(ids) != required or keys != required:
        parser.exit(
            1, "Week 1 requires fixtures and private keys for SC-01 through SC-20.\n"
        )
    results = []
    with TemporaryDirectory() as folder:
        for scenario_id in ids:
            try:
                row = run_case(Path(folder) / f"{scenario_id}.db", scenario_id)
            except (
                OSError,
                ValueError,
                KeyError,
                subprocess.CalledProcessError,
            ) as exc:
                row = {
                    "scenario_id": scenario_id,
                    "passed": False,
                    "failures": [str(exc)],
                }
            results.append(row)
            print(
                scenario_id,
                "PASS" if row["passed"] else "FAIL",
                row.get("status", ""),
                *row["failures"],
            )
    passed = sum(bool(row["passed"]) for row in results)
    print(f"{passed}/{len(results)} passed")
    if args.output:
        args.output.write_text(
            json.dumps(
                {
                    "mode": "deterministic CLI with test approvals, no injected faults",
                    "passed": passed,
                    "total": len(results),
                    "cases": results,
                },
                indent=2,
            )
            + "\n"
        )
    return int(passed != len(results))


if __name__ == "__main__":
    raise SystemExit(main())
