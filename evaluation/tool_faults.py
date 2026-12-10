"""Replay the two seeded SC-01 tool-fault demonstrations in fresh mock worlds."""

import argparse
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any
from unittest.mock import patch

from copilot.db import open_db
from copilot.workflow import decide
from evaluation.grader import load_key
from evaluation.runner import cli, grade_run


def run_case(folder: Path, seed: int, model: str) -> dict[str, Any]:
    app = folder / "app.db"
    with patch.dict(
        os.environ,
        {
            "CHECKPOINT_DB_PATH": str(folder / "checkpoints.db"),
            "CHROMA_PATH": str(folder / "chroma"),
        },
    ):
        run = cli(
            app,
            "run",
            "SC-01",
            "--model",
            model,
            "--prompt-version",
            "v2",
            "--fault-rate",
            "0.30",
            "--seed",
            str(seed),
            "--read-attempts",
            "3",
        )
        rid = run["run_id"]
        attempts = [e["data"] for e in run["events"] if e["event"] == "tool_attempt"]
        timeouts = sum(a["outcome"] == "timeout" for a in attempts)
        file_attempts = [
            a["outcome"]
            for a in attempts
            if (a["tool"], a["call"]) == ("check_file", 2)
        ]
        assert run["config"]["fault_rate"] == 0.3 and run["snapshot"]["receipts"] == []
        if seed == 16:
            assert file_attempts == ["timeout", "ok"]
            assert run["status"] == "awaiting_approval", run["summary"]
            assert any(e["event"] == "model_diagnosis" for e in run["events"])
            with open_db(app) as db:
                decide(db, rid, run["proposal_id"], "approve", "fixture-operator")
            run = cli(app, "show", rid)
            failures = grade_run(run, load_key("SC-01"))
            assert not failures, failures
        else:
            assert file_attempts == ["timeout"] * 3
            assert run["status"] == "escalated" and run["proposal_id"] is None
            assert run["snapshot"]["job"]["status"] == "failed"
            assert run["snapshot"]["settlement"]["settled"] == 0
            assert not any(
                e["event"] in ("decision", "rerun_job", "model_diagnosis")
                for e in run["events"]
            )
        return {
            "read_attempts": len(attempts),
            "timeouts": timeouts,
            "observed_fault_fraction": timeouts / len(attempts),
            "second_file_check": file_attempts,
            "report": run,
        }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    with TemporaryDirectory() as folder:
        outcomes = {
            name: run_case(Path(folder) / name, seed, "qwen2.5:3b")
            for name, seed in (("recovery", 16), ("escalation", 57))
        }
    if args.output:
        args.output.write_text(json.dumps(outcomes, indent=2) + "\n")
    for name, case in outcomes.items():
        run = case["report"]
        sequence = " -> ".join(case["second_file_check"])
        print(
            f"{name} (seed {run['config']['seed']}, {case['timeouts']}/{case['read_attempts']} timeouts): second file check {sequence}. {run['status']}. {run['summary']}"
        )


if __name__ == "__main__":
    main()
