import json
import sqlite3
from typing import Any, Literal
from uuid import uuid4

from fastapi import HTTPException
from pydantic import Field

from evaluation.background import plan

from ..operations.fixtures import Record, scenario_ids
from .catalog import models


class Benchmark(Record):
    mode: Literal[
        "baseline", "source", "models", "memory", "prompt", "matrix", "healing", "rate"
    ]
    scenario_id: str | None = None
    model: Literal["qwen2.5:3b", "qwen2.5:1.5b"] | None = None
    rate: float = Field(default=0.3, ge=0, le=1, allow_inf_nan=False)
    matrix_reads: Literal["bounded", "linked"] = "bounded"


def submit(db: sqlite3.Connection, user: str, request: Benchmark) -> dict[str, str]:
    if request.scenario_id is not None and request.scenario_id not in scenario_ids():
        raise HTTPException(422, "Select a catalog scenario.")
    if (
        request.mode in ("source", "prompt", "memory", "matrix", "models")
        and not request.model
    ):
        raise HTTPException(422, "Choose a live model for this comparison.")
    if request.model:
        info = models()
        if len(info["available"]) < 2 or not info["memory"]:
            raise HTTPException(
                422, "Live benchmarks require both Qwen models and MiniLM."
            )
    job = str(uuid4())
    config = request.model_dump_json(
        exclude={"matrix_reads"} if request.mode != "matrix" else None
    )
    with db:
        db.execute("BEGIN IMMEDIATE")
        if (
            db.execute(
                "SELECT count(*) FROM evaluations WHERE status IN ('running','queued')"
            ).fetchone()[0]
            >= 3
        ):
            raise HTTPException(429, "The benchmark queue is full.")
        db.execute(
            "INSERT INTO evaluations(id,creator,config,status) VALUES(?,?,?,'queued')",
            (job, user, config),
        )
    return {"id": job}


def jobs(db: sqlite3.Connection, job: str | None = None) -> list[dict[str, Any]]:
    result = []
    for row in db.execute(
        """SELECT id,created_at,status,error,config,json_array_length(results) done,
                CASE WHEN ? IS NULL THEN '[]' ELSE results END results FROM evaluations
                WHERE ? IS NULL OR id=? ORDER BY rowid DESC LIMIT 100""",
        (job, job, job),
    ):
        config = json.loads(row["config"])
        result.append(
            {
                **dict(row),
                "config": config,
                "total": len(plan(config)),
                "results": json.loads(row["results"]),
            }
        )
    if job and not result:
        raise HTTPException(404, "Unknown evaluation.")
    return result
