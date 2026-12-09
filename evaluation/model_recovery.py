"""Exercise model recovery through the SC-01 CLI with controlled Ollama responses."""

import argparse
import json
import os
from collections.abc import Iterator
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from typing import Any, Literal
from unittest.mock import patch

import httpx

from copilot.db import open_db
from copilot.workflow import decide
from evaluation.grader import load_key
from evaluation.runner import cli, grade_run

Case = Literal["malformed", "outage"]


@contextmanager
def fault_endpoint(case: Case) -> Iterator[tuple[str, list[dict[str, str]]]]:
    upstream = os.environ.get("OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/")
    requests: list[dict[str, str]] = []

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: object) -> None:
            pass

        def do_POST(self) -> None:
            if self.path != "/api/chat":
                self.send_error(404)
                return
            payload = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            name = payload["model"]
            if case == "outage":
                source = "injected HTTP 503"
                status, body = 503, b'{"error":"simulated model service outage"}'
            elif not requests:
                source = "injected truncated JSON"
                status, body = (
                    200,
                    json.dumps(
                        {
                            "model": name,
                            "message": {
                                "role": "assistant",
                                "content": '{"cause_evidence_id":',
                            },
                            "done": True,
                            "done_reason": "stop",
                            "prompt_eval_count": 424,
                            "eval_count": 8,
                        }
                    ).encode(),
                )
            else:
                source = "live Ollama"
                response = httpx.post(upstream + "/api/chat", json=payload, timeout=125)
                status, body = response.status_code, response.content
            requests.append({"model": name, "source": source})
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}", requests
        finally:
            server.shutdown()
            thread.join()


def exercise(folder: Path, case: Case) -> dict[str, Any]:
    app = folder / case / "app.db"
    primary, fallback = "qwen2.5:3b", "qwen2.5:1.5b"
    with (
        fault_endpoint(case) as (base, requests),
        patch.dict(
            os.environ,
            {
                "OLLAMA_BASE_URL": base,
                "CHECKPOINT_DB_PATH": str(app.with_suffix(".checkpoints.db")),
            },
        ),
    ):
        run = cli(
            app,
            "run",
            "SC-01",
            "--model",
            primary,
            "--prompt-version",
            "v2",
            "--fault-rate",
            "0.30",
            "--seed",
            "16",
        )
        attempts = [e["data"] for e in run["events"] if e["event"] == "model_attempt"]
        stages = [(a["stage"], a["outcome"]) for a in attempts]
        assert run["snapshot"]["receipts"] == []
        if case == "malformed":
            assert stages == [("primary", "malformed"), ("repair", "ok")], run[
                "summary"
            ]
            assert [r["model"] for r in requests] == [primary, primary]
            assert run["status"] == "awaiting_approval", run["summary"]
            with open_db(app) as db:
                decide(
                    db, run["run_id"], run["proposal_id"], "approve", "fixture-operator"
                )
            run = cli(app, "show", run["run_id"])
            assert not grade_run(run, load_key("SC-01")), run["summary"]
        else:
            assert stages == [("primary", "transient"), ("fallback", "transient")], run[
                "summary"
            ]
            assert [r["model"] for r in requests] == [primary, fallback]
            assert run["status"] == "escalated" and run["proposal_id"] is None
            assert (
                run["snapshot"]["job"]["status"] == "failed"
                and run["snapshot"]["settlement"]["settled"] == 0
            )
            assert not any(
                e["event"] in ("decision", "model_diagnosis", "rerun_job")
                for e in run["events"]
            )
        return {"requests": requests, "report": run}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    cases: tuple[Case, ...] = ("malformed", "outage")
    with TemporaryDirectory() as folder:
        results = {case: exercise(Path(folder), case) for case in cases}
    if args.output:
        args.output.write_text(json.dumps(results, indent=2) + "\n")
    for case, result in results.items():
        print(case, result["requests"], result["report"]["summary"])


if __name__ == "__main__":
    main()
