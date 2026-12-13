"""Read operational signals without exposing requests, credentials or evidence."""

import os
import sqlite3
import time
from pathlib import Path
from typing import Any

import httpx

from .trace_export import phoenix_headers
from .tracing import trace_id


def snapshot(db: sqlite3.Connection, path: Path) -> dict[str, Any]:
    queue, oldest = (
        db.execute("""SELECT count(*),coalesce(max(unixepoch()-unixepoch(created_at)),0)
        FROM runs WHERE status='queued'""").fetchone()
    )
    heartbeat = path.with_suffix(".heartbeat")
    age = (
        round(max(0, time.time() - heartbeat.stat().st_mtime), 1)
        if heartbeat.exists()
        else None
    )
    orphaned = db.execute("""SELECT count(*) FROM receipts c LEFT JOIN proposals p ON p.id=c.proposal_id
        LEFT JOIN decisions d ON d.proposal_id=p.id AND d.plan_hash=p.plan_hash AND d.choice='approve'
        WHERE d.proposal_id IS NULL""").fetchone()[0]
    terminal = {trace_id(row[0]) for row in db.execute("SELECT run_id FROM reports")}
    result = {
        "queued": queue,
        "oldest_queued_seconds": oldest,
        "heartbeat_age_seconds": age,
        "heartbeat_alert": age is None or age > 60,
        "receipts_without_matching_approval": orphaned,
        "model_failures": db.execute(
            "SELECT count(*) FROM model_attempts WHERE outcome NOT IN ('ok','started')"
        ).fetchone()[0],
        "tool_retries": db.execute(
            "SELECT count(*) FROM events WHERE kind='tool_attempt' AND json_extract(data_json,'$.attempt')>1"
        ).fetchone()[0],
        "terminal_runs": len(terminal),
        "missing_terminal_trace_ids": None,
        "collector": "unconfigured",
    }
    endpoint = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT")
    if endpoint:
        params = {"limit": "100"}
        try:
            while True:
                page = httpx.get(
                    endpoint.rstrip("/") + "/v1/projects/settlement-copilot/traces",
                    params=params,
                    headers=phoenix_headers(),
                    timeout=10,
                )
                page.raise_for_status()
                data = page.json()
                terminal.difference_update(t["trace_id"] for t in data["data"])
                if not data["next_cursor"] or not terminal:
                    break
                params["cursor"] = data["next_cursor"]
            result.update(
                collector="available", missing_terminal_trace_ids=sorted(terminal)
            )
        except (httpx.HTTPError, ValueError, KeyError):
            result["collector"] = "unavailable"
    return result
