"""Exercise real Ollama diagnosis with a previously verified historical fixture."""

import json
import os
from importlib.metadata import version
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any
from unittest.mock import patch

import httpx

from copilot.db import open_db
from copilot.operations.fixtures import load_scenario
from copilot.workflow import decide, report, start
from evaluation.grader import load_key
from evaluation.runner import cli, grade_run


def exercise(folder: Path, model: str = "qwen2.5:3b") -> dict[str, Any]:
    app = folder / "app.db"
    # Historical replay of the delayed futures delivery, dated before SC-01.
    # It earns eligibility through the same approval, receipt and verification path.
    source = load_scenario("SC-20")
    at = "2026-01-10T02:07:00Z"
    archive = source.model_copy(
        update={
            "alert_at": at,
            "logs": [log.model_copy(update={"at": at}) for log in source.logs],
        }
    )
    with patch.dict(
        os.environ,
        {
            "CHECKPOINT_DB_PATH": str(folder / "checkpoints.db"),
            "CHROMA_PATH": str(folder / "chroma"),
        },
    ):
        with open_db(app) as db:
            prior_id = start(db, archive)
            proposal_id = report(db, prior_id)["proposal_id"]
            assert isinstance(proposal_id, str)
            decide(db, prior_id, proposal_id, "approve", "fixture-operator")
            prior_report = report(db, prior_id)
            assert not grade_run(prior_report, load_key("SC-20"))
        pending = cli(app, "run", "SC-01", "--model", model)
        if pending["status"] != "awaiting_approval":
            raise RuntimeError(pending["summary"])
        result = next(
            e["data"] for e in pending["events"] if e["event"] == "model_diagnosis"
        )
        assert result["findings"]["cause_evidence_id"] == "log-04"
        assert "0 of 1,240 trades settled at diagnosis" in result["summary"]
        assert prior_id in result["findings"]["prior_run_ids"]
        assert result["findings"]["file_evidence_id"] == "file-02"
        assert 0 < result["input_tokens"] <= result["preflight_bound"] <= 3000
        cli(
            app,
            "decide",
            pending["run_id"],
            "approve",
            "--proposal",
            pending["proposal_id"],
        )
        final = cli(app, "show", pending["run_id"])
        failures = grade_run(final, load_key("SC-01"))
        assert not failures, failures
        tags = httpx.get(
            os.environ.get("OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/")
            + "/api/tags",
            timeout=10,
        )
        tags.raise_for_status()
        model_digest = next(
            entry["digest"] for entry in tags.json()["models"] if entry["name"] == model
        )
        return {
            "litellm_version": version("litellm"),
            "model_digest": model_digest,
            "run_id": final["run_id"],
            "scenario_id": "SC-01",
            "provider": "LiteLLM / Ollama",
            "prior_verification": {
                "run_id": prior_id,
                "alert_at": at,
                "status": prior_report["status"],
                "snapshot": prior_report["snapshot"],
            },
            "diagnosis": result,
            "observations": [
                e["data"]
                for e in pending["events"]
                if e["event"] in ("read_logs", "check_file")
            ],
            "approval": "test fixture",
            "status": final["status"],
            "snapshot": final["snapshot"],
            "private_key_passed": True,
        }


def main() -> None:
    with TemporaryDirectory() as folder:
        print(json.dumps(exercise(Path(folder)), indent=2))


if __name__ == "__main__":
    main()
