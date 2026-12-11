"""Run or resume the five measured batches. Each case has independent durable stores."""

import getpass
import hashlib
import json
import os
from pathlib import Path
from typing import Any

import httpx

from copilot.db import open_db
from copilot.model import fallback_model
from copilot.operations.fixtures import load_scenario, scenario_ids
from copilot.operations.retries import FaultPolicy
from copilot.prompt import PromptVersion
from copilot.tracing import flush_traces, trace_id
from copilot.workflow import decide, enqueue, report, work
from evaluation.grader import load_key
from evaluation.runner import grade_run

ROOT = Path(os.getenv("EVALUATION_SOURCE_ROOT", Path(__file__).resolve().parents[1]))
BATCHES: dict[str, tuple[PromptVersion, float, bool]] = {
    "A": ("v2", 0.0, True),
    "B": ("v2", 0.0, False),
    "C": ("v2", 0.3, True),
    "D": ("v2", 0.3, False),
    "E": ("v1", 0.0, True),
}


def save(path: Path, value: object) -> None:
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n")
    temp.replace(path)


def manifest() -> dict[str, Any]:
    models = httpx.get(
        os.environ.get("OLLAMA_BASE_URL", "http://127.0.0.1:11434") + "/api/tags"
    ).json()["models"]
    digests = {m["name"]: m["digest"] for m in models}
    primary = os.getenv("PRIMARY_MODEL") or "qwen2.5:3b"
    fallback = fallback_model(primary)
    paths = [
        p
        for pattern in (
            "data/**/*.json",
            "src/copilot/**/*.py",
            "src/copilot/prompts/*.yaml",
            "evaluation/grader.py",
            "evaluation/runner.py",
            "uv.lock",
        )
        for p in ROOT.glob(pattern)
    ]
    key_root = Path(os.getenv("EVALUATION_KEYS_PATH", ROOT / "evaluation/ground_truth"))
    hashes = {
        str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in paths
    }
    for case in scenario_ids():
        key = key_root / (case + ".json")
        hashes["evaluation/ground_truth/" + key.name] = hashlib.sha256(
            key.read_bytes()
        ).hexdigest()
    return {
        "batches": {key: list(cfg) for key, cfg in BATCHES.items()},
        "seed": 42,
        "primary": primary,
        "fallback": fallback,
        "context_limit": os.getenv("MODEL_CONTEXT_LIMIT", "4096"),
        "models": {
            name: digests[name] for name in (primary, fallback, "all-minilm:latest")
        },
        "files": hashes,
    }


def run(folder: Path, review: bool = False) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    frozen = manifest()
    path = folder / "manifest.json"
    if path.exists() and json.loads(path.read_text()) != frozen:
        raise ValueError("Configuration differs from the frozen evaluation manifest.")
    if not path.exists():
        save(path, frozen)
    endpoint = os.environ.get("OTEL_EXPORTER_OTLP_ENDPOINT")
    if not endpoint:
        raise ValueError(
            "Set OTEL_EXPORTER_OTLP_ENDPOINT to the Phoenix HTTP endpoint."
        )
    for batch, (prompt, rate, healing) in BATCHES.items():
        for case in scenario_ids():
            directory = folder / batch / case
            if review and not (directory / "app.db").exists():
                continue
            directory.mkdir(parents=True, exist_ok=True)
            os.environ["CHECKPOINT_DB_PATH"] = str(directory / "checkpoints.db")
            os.environ["CHROMA_PATH"] = str(directory / "index.chroma")
            with open_db(directory / "app.db") as db:
                row = db.execute("SELECT id FROM runs").fetchone()
                if review and row is None:
                    continue
                rid = (
                    row[0]
                    if row
                    else enqueue(
                        db,
                        load_scenario(case),
                        ollama_model=frozen["primary"],
                        prompt_version=prompt,
                        policy=FaultPolicy(
                            seed=frozen["seed"], fault_rate=rate, healing=healing
                        ),
                    )
                )
                work(db, rid)
                result = report(db, rid)
                if review and result["status"] == "awaiting_approval":
                    print(batch, case, json.dumps(result, indent=2))
                    choice = input("Decision [approve/reject/skip/quit]: ").strip()
                    if choice == "quit":
                        return
                    if choice in ("approve", "reject"):
                        decide(
                            db,
                            rid,
                            str(result["proposal_id"]),
                            "approve" if choice == "approve" else "reject",
                            getpass.getuser(),
                        )
                        result = report(db, rid)
                events = [
                    dict(r)
                    for r in db.execute(
                        "SELECT kind,data_json,at FROM events WHERE run_id=? ORDER BY id",
                        (rid,),
                    )
                ]
                times = dict(
                    db.execute(
                        "SELECT created_at,updated_at FROM runs WHERE id=?", (rid,)
                    ).fetchone()
                )
                terminal = result["status"] in ("resolved", "rejected", "escalated")
                record = {
                    "batch": batch,
                    "case": case,
                    "trace_id": trace_id(rid),
                    **times,
                    "failures": grade_run(result, load_key(case)) if terminal else None,
                    "attempts": [
                        dict(r)
                        for r in db.execute(
                            "SELECT stage,model,outcome,started_at FROM model_attempts WHERE run_id=?",
                            (rid,),
                        )
                    ],
                    "timeline": events,
                    "report": result,
                }
                save(directory / ("review.json" if review else "run.json"), record)
                print(batch, case, result["status"], flush=True)
            flush_traces(endpoint)
