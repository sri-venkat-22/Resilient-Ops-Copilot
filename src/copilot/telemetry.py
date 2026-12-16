"""Worker-local observation scope. No global provider patches or credential capture."""

import json
import os
import sqlite3
import time
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field
from typing import Any
from uuid import uuid4

import httpx
from opentelemetry import trace


@dataclass
class Observer:
    db: sqlite3.Connection
    rid: str
    config: dict[str, Any]
    stage: str = ""
    payload: dict[str, Any] = field(default_factory=dict)


_current: ContextVar[Observer | None] = ContextVar("console", default=None)


@contextmanager
def observe(db: sqlite3.Connection, rid: str) -> Iterator[Observer | None]:
    row = db.execute("SELECT config_json FROM runs WHERE id=?", (rid,)).fetchone()
    config = json.loads(row[0] or "{}") if row else {}
    observer = Observer(db, rid, config) if config.get("console") else None
    token = _current.set(observer)
    try:
        yield observer
    finally:
        _current.reset(token)


def option(name: str, default: Any = None) -> Any:
    obs = _current.get()
    return obs.config.get(name, default) if obs else default


def active_span() -> str | None:
    span_id = trace.get_current_span().get_span_context().span_id
    return f"{span_id:016x}" if span_id else None


def emit(kind: str, **data: Any) -> None:
    obs = _current.get()
    if not obs:
        return
    from .tracing import trace_id

    span_id = active_span()
    if span_id:
        data.setdefault("span_id", span_id)
    db = obs.db
    commit = not db.in_transaction
    db.execute(
        "INSERT INTO events(run_id,event,data_json,event_key,kind,trace_id) VALUES (?,?,?,?,?,?)",
        (obs.rid, kind, json.dumps(data), str(uuid4()), kind, trace_id(obs.rid)),
    )
    if commit:
        db.commit()


def prune(db: sqlite3.Connection) -> None:
    with db:
        db.execute(
            "DELETE FROM llm_exchanges WHERE created_at<=unixepoch()-?",
            (max(0, int(os.getenv("CAPTURE_RETENTION_DAYS", "7"))) * 86400,),
        )


def capture(**values: Any) -> None:
    obs = _current.get()
    if not obs or not obs.config.get("capture") or not obs.stage:
        return
    from .tracing import trace_id

    obs.payload.update(values)
    with obs.db:
        obs.db.execute(
            """INSERT INTO llm_exchanges(run_id,stage,trace_id,payload) VALUES(?,?,?,?)
                       ON CONFLICT(run_id,stage) DO UPDATE SET payload=excluded.payload""",
            (obs.rid, obs.stage, trace_id(obs.rid), json.dumps(obs.payload)),
        )


def begin_attempt(stage: str, model: str) -> None:
    obs = _current.get()
    if obs:
        obs.stage = stage
        obs.payload = {}
        capture(model=model, prompt_version=option("prompt_version"))
        emit("model_started", stage=stage, model=model)


@contextmanager
def transport(timeout: float) -> Iterator[dict[str, Any]]:
    if not option("console"):
        yield {}
        return
    from litellm.llms.custom_httpx.http_handler import HTTPHandler

    def sending(request: httpx.Request) -> None:
        if option("capture"):
            capture(request_json=request.content.decode())

    def received(response: httpx.Response) -> None:
        response.read()
        if option("capture"):
            capture(response_json=response.text, http_status=response.status_code)
        try:
            body = response.json()
        except ValueError:
            if option("capture"):
                capture(raw_response=response.text)
            return
        if isinstance(body, dict):
            timing = {
                label: body[key] / 1_000_000
                for label, key in [
                    ("load", "load_duration"),
                    ("prompt", "prompt_eval_duration"),
                    ("generation", "eval_duration"),
                    ("total", "total_duration"),
                ]
                if isinstance(body.get(key), (int, float))
            }
            if timing:
                emit("inference_timings", stage=attempt(), timing_ms=timing)
            if not option("capture"):
                return
            capture(
                raw_response=(body.get("message") or {}).get("content")
                if isinstance(body.get("message"), dict)
                else response.text,
                input_tokens=body.get("prompt_eval_count"),
                output_tokens=body.get("eval_count"),
            )

    with httpx.Client(
        timeout=timeout, event_hooks={"request": [sending], "response": [received]}
    ) as client:
        yield {"client": HTTPHandler(client=client, timeout=timeout)}


@contextmanager
def measure(stage: str, **attrs: Any) -> Iterator[dict[str, Any]]:
    started = time.monotonic()
    emit("stage_started", stage=stage, **attrs)
    result: dict[str, Any] = {}
    try:
        yield result
    except BaseException as exc:
        result["error"] = type(exc).__name__
        raise
    finally:
        emit(
            "stage_completed",
            stage=stage,
            duration_ms=round((time.monotonic() - started) * 1000, 3),
            **attrs,
            **result,
        )


def attempt() -> str:
    obs = _current.get()
    return obs.stage if obs else ""
