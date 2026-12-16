import asyncio
import json
import sqlite3
from collections.abc import AsyncIterator
from pathlib import Path
from typing import Any

from fastapi import Request
from fastapi.responses import StreamingResponse

from ..db import open_db
from . import auth


def read_events(
    db: sqlite3.Connection,
    rid: str,
    after: int = 0,
    limit: int = 500,
    kinds: tuple[str, ...] = (),
) -> list[dict[str, Any]]:
    where = " AND kind IN (" + ",".join("?" for _ in kinds) + ")" if kinds else ""
    rows = db.execute(
        "SELECT id,event_key,kind,trace_id,at,data_json FROM events WHERE run_id=? AND id>?"
        + where
        + " ORDER BY id LIMIT ?",
        (rid, after, *kinds, limit),
    )
    events = []
    for row in rows:
        event = dict(row)
        event["data"] = json.loads(event.pop("data_json"))
        events.append(event)
    return events


def stream(path: Path, rid: str, cursor: int, request: Request) -> StreamingResponse:
    token = request.cookies.get(auth.COOKIE, "")

    def poll(after: int) -> tuple[list[dict[str, Any]], bool]:
        with open_db(path) as db:
            if not auth.identity(db, token):
                return [], True
            done = db.execute(
                "SELECT finished FROM workflow_requests WHERE run_id=?", (rid,)
            ).fetchone()
            return read_events(db, rid, after), bool(not done or done[0])

    async def generate() -> AsyncIterator[str]:
        after = cursor
        idle = 0
        while not await request.is_disconnected():
            rows, done = await asyncio.to_thread(poll, after)
            for row in rows:
                after = row["id"]
                yield f"id: {after}\ndata: {json.dumps(row)}\n\n"
            if len(rows) == 500:
                continue
            if done:
                yield "event: end\ndata: {}\n\n"
                return
            idle = 0 if rows else idle + 1
            if idle % 30 == 29:
                yield ": keepalive\n\n"
            await asyncio.sleep(0.3 if idle < 10 else 1)

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"},
    )
