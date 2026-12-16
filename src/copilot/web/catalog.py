"""Read models for the settlement console. Never serialize an entire fixture."""

import json
import os
import sqlite3
from typing import Any, get_args

import httpx
from fastapi import HTTPException

from ..model import MODELS
from ..operations.fixtures import Runbook, load_scenario, public_record, scenario_ids
from ..prompt import PromptVersion, load_prompt

TITLES = [
    "Missing exchange file",
    "Missing expiry input",
    "Clearing close timeout",
    "Delayed cash ledger",
    "Netting delivery in transit",
    "Interrupted equities posting",
    "Unposted bond coupons",
    "Allocation mismatch",
    "Truncated unit file",
    "Custody manifest mismatch",
    "Quarantined rights archive",
    "Late completion alert",
    "Duplicate block trade alert",
    "Rates writer outage",
    "Treasury connection lost",
    "Transfer count mismatch",
    "Split margin delivery",
    "Competing overnight writer",
    "Interrupted dividend posting",
    "Delayed variation feed",
]


def book(bid: str) -> Runbook:
    try:
        return Runbook.model_validate_json(public_record("runbooks", bid))
    except ValueError as exc:
        raise HTTPException(404, "Unknown runbook.") from exc


def books() -> list[Runbook]:
    return [
        book(b) for b in sorted({load_scenario(s).runbook_id for s in scenario_ids()})
    ]


def scenario(sid: str) -> dict[str, Any]:
    if sid not in scenario_ids():
        raise HTTPException(404, "Unknown scenario.")
    s = load_scenario(sid)
    return {
        **s.model_dump(
            include={
                "scenario_id",
                "fixture_version",
                "job",
                "settlement",
                "file_name",
                "alert_at",
                "logs",
                "runbook_id",
                "control",
            }
        ),
        "title": TITLES[int(sid[3:]) - 1],
        "job_id": s.job.job_id,
    }


def prompts() -> list[dict[str, Any]]:
    return [
        {**p.model_dump(), "hash": p.digest}
        for version in get_args(PromptVersion)
        if (p := load_prompt(version))
    ]


def models() -> dict[str, Any]:
    base = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/")
    try:
        response = httpx.get(base + "/api/tags", timeout=2)
        response.raise_for_status()
        tags = response.json()["models"]
        if not isinstance(tags, list) or not all(
            isinstance(m, dict) and isinstance(m.get("name"), str) for m in tags
        ):
            raise ValueError("Invalid model inventory")
        installed = [m["name"] for m in tags]
        online = True
    except (httpx.HTTPError, ValueError, KeyError, TypeError):
        installed = []
        online = False
    return dict(
        online=online,
        installed=installed,
        available=[m for m in MODELS if m in installed],
        memory=bool(set(installed) & {"all-minilm", "all-minilm:latest"}),
        phoenix=os.getenv("PHOENIX_TRACE_URL", ""),
        retention_days=int(os.getenv("CAPTURE_RETENTION_DAYS", "7")),
    )


def stats(db: sqlite3.Connection) -> dict[str, Any]:
    counts = dict(db.execute("SELECT status,count(*) FROM runs GROUP BY status"))
    resolution = db.execute("""SELECT avg((julianday(updated_at)-julianday(created_at))*86400000)
        FROM runs WHERE status='resolved'""").fetchone()[0]
    ai = db.execute("""SELECT avg(outcome='ok' AND NOT EXISTS
        (SELECT 1 FROM events e WHERE e.run_id=m.run_id AND e.kind='diagnosis_error'))
        FROM model_attempts m JOIN runs r ON r.id=m.run_id
        WHERE outcome NOT IN ('started','skipped') AND r.status NOT IN ('queued','investigating')""").fetchone()[
        0
    ]
    recovery = db.execute("""SELECT avg(status='resolved' AND c.proposal_id IS NOT NULL)
        FROM runs r JOIN decisions d ON r.proposal_id=d.proposal_id LEFT JOIN receipts c ON c.proposal_id=d.proposal_id
        WHERE d.choice='approve' AND status IN ('resolved','escalated')""").fetchone()[
        0
    ]
    days = [
        dict(row)
        for row in db.execute("""SELECT date(created_at) day,count(*) runs,
      sum(status='resolved') resolved,sum(status='escalated') escalated FROM runs
      WHERE date(created_at)>=date('now','-29 days') GROUP BY day ORDER BY day""")
    ]
    return dict(
        scenarios=len(scenario_ids()),
        total=sum(counts.values()),
        counts=counts,
        resolution=resolution,
        ai=ai,
        recovery=recovery,
        days=days,
    )


def summary(r: sqlite3.Row) -> dict[str, Any]:
    row = dict(r)
    row["config"] = json.loads(row.pop("config_json") or "{}")
    return row
