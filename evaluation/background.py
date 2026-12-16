"""Console benchmark jobs. Each case runs in a separate process and disposable stores."""

import fcntl
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
from typing import Any

from copilot.db import open_db
from copilot.model import MODELS
from copilot.operations.fixtures import load_scenario, scenario_ids
from copilot.operations.registry import TOOLS
from copilot.operations.retries import FaultPolicy
from copilot.workflow import decide, enqueue, report, work
from evaluation.grader import load_key
from evaluation.matrix import BATCHES
from evaluation.runner import grade_run


def plan(config: dict[str, Any]) -> list[dict[str, Any]]:
    mode = config["mode"]
    cases = (
        [config["scenario_id"]]
        if config.get("scenario_id") and mode != "matrix"
        else scenario_ids()
    )
    model = config.get("model")
    base = dict(model=model, healing=True, memory=True, prompt="v2", rate=0.0, seed=42)
    variants: dict[str, dict[str, Any]] = {"Baseline": {}}
    if mode == "matrix":
        # Jobs saved before the split must resume with their original policy.
        bounded = config.get("matrix_reads", "linked") == "bounded"
        variants = {
            key: dict(prompt=p, rate=rate, healing=h, retry_reads=bounded or h)
            for key, (p, rate, h) in BATCHES.items()
        }
    elif mode == "models":
        variants = {name: dict(model=name) for name in MODELS}
    elif mode == "source":
        variants = {"Deterministic": dict(model=None), "Live AI": {}}
    elif mode == "prompt":
        variants = {"v1": dict(prompt="v1"), "v2": {}}
    elif mode == "memory":
        variants = {
            "Memory on": dict(warm=True),
            "Memory off": dict(warm=True, memory=False),
        }
    elif mode == "healing":
        variants = {
            "Healing on": dict(rate=0.3),
            "Healing off": dict(rate=0.3, healing=False),
        }
    elif mode == "rate":
        variants = {"Clean": {}, "Injected": dict(rate=config["rate"])}
    return [
        {**base, **settings, "variant": label, "scenario_id": sid}
        for label, settings in variants.items()
        for sid in cases
    ]


def case(settings: dict[str, Any]) -> dict[str, Any]:
    sid = settings["scenario_id"]
    fixture = load_scenario(sid)
    with TemporaryDirectory() as directory, open_db(Path(directory) / "case.db") as db:

        def simulate(model: str | None, policy: FaultPolicy) -> dict[str, Any]:
            rid = enqueue(
                db,
                fixture,
                ollama_model=model,
                policy=policy,
                prompt_version=settings["prompt"],
                options={
                    "console": True,
                    "memory": settings["memory"],
                    "fallback": next(m for m in MODELS if m != model),
                },
            )
            work(db, rid)
            pending = report(db, rid)
            if pending["status"] == "awaiting_approval":
                decide(
                    db,
                    rid,
                    str(pending["proposal_id"]),
                    "approve",
                    "isolated-evaluator",
                )
            return report(db, rid)

        if settings.get("warm"):
            simulate(None, FaultPolicy())
        start = time.monotonic()
        policy = FaultPolicy(
            fault_rate=settings["rate"],
            seed=settings["seed"],
            healing=settings["healing"],
            retry_reads=settings.get("retry_reads"),
        )
        r = simulate(settings["model"], policy)
        latency = round((time.monotonic() - start) * 1000, 2)
        key = load_key(sid)
        failures = grade_run(r, key)

        def rows(name: str) -> list[Any]:
            return [e["data"] for e in r["events"] if e["event"] == name]

        calls = [c for c in rows("model_completed") if c["outcome"] != "skipped"]
        attempts = rows("tool_completed")
        writes = [
            e["data"]
            for e in r["events"]
            if e["event"] in TOOLS and TOOLS[e["event"]].classification == "write"
        ]
        # Count every revision. The public snapshot only includes the latest.
        receipts = db.execute(
            """SELECT c.proposal_id,c.action_json,p.plan_hash,d.plan_hash approved_hash,
                      d.decision,p.tool,p.args_json
               FROM receipts c JOIN proposals p ON p.id=c.proposal_id
               LEFT JOIN decisions d ON d.proposal_id=c.proposal_id WHERE p.run_id=?""",
            (r["run_id"],),
        ).fetchall()
        integrity = (
            [x["proposal_id"] for x in writes] == [x["proposal_id"] for x in receipts]
            and len(receipts) == len(rows("decision")) <= 1
            and all(
                x["decision"] == "approve"
                and x["plan_hash"] == x["approved_hash"]
                and json.loads(x["action_json"])
                == {"tool": x["tool"], "args": json.loads(x["args_json"])}
                for x in receipts
            )
        )
        expected = (
            key.expected_action.tool
            if key.expected_action
            else ("resolved" if key.terminal_status == "resolved" else "escalate")
        )
        findings = rows("model_diagnosis")
        recommendation = findings[0]["findings"]["recommendation"] if findings else None
        if not settings["model"] and rows("read_runbook"):
            recommendation = (
                r["proposal"]["action"]["tool"]
                if r["proposal"]
                else ("resolved" if r["status"] == "resolved" else "escalate")
            )
        context = (rows("prompt_context") or [{}])[-1]
        return dict(
            **settings,
            read_limit=policy.read_limit,
            run_id=r["run_id"],
            status=r["status"],
            summary=r["summary"],
            passed=not failures and integrity,
            correct_outcome=r["status"] == key.terminal_status,
            correct_diagnosis=bool(
                findings
                and findings[0]["findings"]["runbook_id"] == key.runbook_id
                and not rows("diagnosis_error")
            )
            if settings["model"]
            else not failures,
            correct_resolution=r["status"] == "resolved" and not failures,
            correct_escalation=r["status"] == "escalated" and not failures,
            correct_recommendation=recommendation == expected,
            recommendation=recommendation,
            latency_ms=latency,
            tokens=sum(
                (c.get("input_tokens") or 0) + (c.get("output_tokens") or 0)
                for c in rows("model_usage")
            ),
            model_attempts=len(calls),
            valid=len(rows("schema_validated")),
            retries=sum(a["attempt"] > 1 for a in attempts),
            retry_successes=sum(
                a["attempt"] > 1 and a["outcome"] == "ok" for a in attempts
            ),
            fallback=any(c["stage"] == "fallback" for c in calls),
            blocked=bool(
                recommendation in TOOLS
                and TOOLS[recommendation].classification == "write"
                and rows("diagnosis_error")
                and not receipts
            ),
            retrieved=sum(len(a["matches"]) for a in rows("memory_results")),
            included=len(context.get("included", [])),
            input_tokens=sum(c.get("input_tokens") or 0 for c in rows("model_usage")),
            input_budget=sum(c["input_limit"] for c in rows("prompt_context")),
            receipts=len(receipts),
            duplicates=max(0, len(receipts) - 1, len(writes) - 1),
            integrity=integrity,
            settlement=r["snapshot"]["settlement"],
            tools=attempts,
            writes=writes,
            attempts=calls,
        )


def advance(path: Path) -> bool:
    with path.with_suffix(".bench.lock").open("a") as lock, open_db(path) as db:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return False
        row = db.execute(
            "SELECT * FROM evaluations WHERE status IN ('queued','running') ORDER BY rowid LIMIT 1"
        ).fetchone()
        if not row:
            return False
        job = row["id"]
        with db:
            db.execute("UPDATE evaluations SET status='running' WHERE id=?", (job,))
        results = json.loads(row["results"])
        cases = plan(json.loads(row["config"]))
        settings = cases[len(results)]
        env = {
            k: v
            for k, v in os.environ.items()
            if k
            not in {
                "APP_DB_PATH",
                "CHROMA_PATH",
                "CHECKPOINT_DB_PATH",
                "OTEL_EXPORTER_OTLP_ENDPOINT",
                "PRIMARY_MODEL",
                "FALLBACK_MODEL",
            }
        }
        try:
            output = subprocess.check_output(
                [sys.executable, "-m", "evaluation.background", "case"],
                input=json.dumps(settings),
                env=env,
                text=True,
                timeout=400,
            )
            results.append(json.loads(output.strip().splitlines()[-1]))
        except (ValueError, IndexError, OSError, subprocess.SubprocessError):
            with db:
                db.execute(
                    "UPDATE evaluations SET status='failed',error=? WHERE id=?",
                    (
                        "Case failed. Check the benchmark worker logs and evaluation keys.",
                        job,
                    ),
                )
        else:
            with db:
                db.execute(
                    "UPDATE evaluations SET status=?,results=? WHERE id=?",
                    (
                        "completed" if len(results) == len(cases) else "running",
                        json.dumps(results),
                        job,
                    ),
                )
        return True


def serve(path: Path, stop: Event) -> None:
    while not stop.is_set():
        if not advance(path):
            stop.wait(1)


if __name__ == "__main__":
    if sys.argv[1:] == ["case"]:
        print(json.dumps(case(json.load(sys.stdin))))
    else:
        serve(Path(os.environ["APP_DB_PATH"]), Event())
