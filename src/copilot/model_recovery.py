"""Bounded model calls, with a durable attempt ledger and per-model circuit."""

import hashlib
import os
import sqlite3
import time

import httpx

from . import model, telemetry
from .memory import retrieve
from .operations.investigation import Investigation
from .prompt import Prompt, load_prompt
from .tracing import span

FAILURE_LIMIT = 3
COOLDOWN = 30.0
CALL_TIMEOUT = 120.0
TOTAL_TIMEOUT = 240.0


def _reserve(
    db: sqlite3.Connection,
    run_id: str,
    stage: str,
    name: str,
    endpoint: str,
    healing: bool,
) -> sqlite3.Row:
    # The workflow holds its single-worker lock throughout diagnosis. Reserve before
    # inference so a process crash cannot spend the same attempt twice.
    with db:
        db.execute("BEGIN IMMEDIATE")
        now = time.time()
        prior = db.execute(
            "SELECT * FROM model_attempts WHERE run_id=? AND stage=?", (run_id, stage)
        ).fetchone()
        if prior is not None:
            if prior["outcome"] == "started":
                db.execute(
                    "UPDATE model_attempts SET outcome='interrupted',detail='Worker stopped during inference' WHERE run_id=? AND stage=?",
                    (run_id, stage),
                )
                db.execute(
                    """UPDATE llm_exchanges SET payload=json_set(payload,
                       '$.validation_status','interrupted','$.error_message','Worker stopped during inference')
                       WHERE run_id=? AND stage=?""",
                    (run_id, stage),
                )
        else:
            circuit, outcome, detail = (
                "closed" if healing else "disabled",
                "started",
                "",
            )
            row = db.execute(
                "SELECT failures,open_until FROM model_circuits WHERE endpoint=? AND model=?",
                (endpoint, name),
            ).fetchone()
            if healing and row and row["failures"] >= FAILURE_LIMIT:
                if now < row["open_until"]:
                    circuit, outcome, detail = "open", "skipped", "Circuit cooldown"
                else:
                    circuit = "half_open"
                    db.execute(
                        "UPDATE model_circuits SET open_until=? WHERE endpoint=? AND model=?",
                        (now + COOLDOWN, endpoint, name),
                    )
            db.execute(
                "INSERT INTO model_attempts(run_id,stage,model,started_at,circuit,outcome,detail) VALUES (?,?,?,?,?,?,?)",
                (run_id, stage, name, now, circuit, outcome, detail),
            )
        saved: sqlite3.Row = db.execute(
            "SELECT * FROM model_attempts WHERE run_id=? AND stage=?", (run_id, stage)
        ).fetchone()
        return saved


def _finish(
    db: sqlite3.Connection,
    row: sqlite3.Row,
    endpoint: str,
    outcome: str,
    detail: str,
    review: model.ModelReview | None = None,
) -> None:
    circuit = row["circuit"]
    with db:
        if circuit != "disabled":
            if outcome == "transient":
                failures = db.execute(
                    """INSERT INTO model_circuits VALUES (?,?,1,0)
                    ON CONFLICT(endpoint,model) DO UPDATE SET failures=failures+1
                    RETURNING failures""",
                    (endpoint, row["model"]),
                ).fetchone()[0]
                if failures >= FAILURE_LIMIT:
                    circuit = "opened" if circuit != "half_open" else "reopened"
                    db.execute(
                        "UPDATE model_circuits SET open_until=? WHERE endpoint=? AND model=?",
                        (time.time() + COOLDOWN, endpoint, row["model"]),
                    )
            else:
                db.execute(
                    "DELETE FROM model_circuits WHERE endpoint=? AND model=?",
                    (endpoint, row["model"]),
                )
                if circuit == "half_open":
                    circuit = "probe_closed"
        db.execute(
            "UPDATE model_attempts SET circuit=?,outcome=?,detail=?,review_json=? WHERE run_id=? AND stage=?",
            (
                circuit,
                outcome,
                detail,
                review.model_dump_json() if review else None,
                row["run_id"],
                row["stage"],
            ),
        )


def _failure(exc: Exception) -> tuple[str, str]:
    if isinstance(exc, model.MalformedFindings):
        return "malformed", str(exc)
    # Use provider HTTP status and transport types, never raw response bodies.
    from litellm.exceptions import APIConnectionError, Timeout

    status = getattr(exc, "status_code", None)
    if status == 404:
        return "unavailable", "Model unavailable (HTTP 404)"
    if (
        isinstance(
            exc,
            (
                TimeoutError,
                ConnectionError,
                httpx.TransportError,
                Timeout,
                APIConnectionError,
            ),
        )
        or status in (408, 429)
        or isinstance(status, int)
        and 500 <= status < 600
    ):
        detail = type(exc).__name__
        if isinstance(status, int):
            detail += f" (HTTP {status})"
        elif isinstance(exc, TimeoutError):
            detail += f" ({str(exc)[:100]})"
        return "transient", detail
    return "rejected", str(exc)[:160] if isinstance(exc, ValueError) else type(
        exc
    ).__name__


def diagnose(
    db: sqlite3.Connection,
    run_id: str,
    primary: str,
    evidence: Investigation,
    prompt: Prompt,
    healing: bool,
) -> model.ModelReview:
    if primary not in model.MODELS:
        raise ValueError(f"Unsupported local model {primary!r}")
    saved = db.execute(
        "SELECT review_json FROM model_attempts WHERE run_id=? AND outcome='ok'",
        (run_id,),
    ).fetchone()
    if saved:
        return model.ModelReview.model_validate_json(saved[0])
    first = db.execute(
        "SELECT min(started_at) FROM model_attempts WHERE run_id=?", (run_id,)
    ).fetchone()[0]
    elapsed = max(0.0, time.time() - first) if first is not None else 0.0
    deadline = time.monotonic() + TOTAL_TIMEOUT - elapsed
    base = os.environ.get("OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/")
    endpoint = hashlib.sha256(base.encode()).hexdigest()
    with (
        span("retrieve verified history", "RETRIEVER"),
        telemetry.measure("memory", enabled=telemetry.option("memory", True)) as result,
    ):
        priors = (
            retrieve(db, run_id, evidence, base)
            if telemetry.option("memory", True)
            else []
        )
        result["retrieved"] = len(priors)
    errors: list[str] = []
    outcome, detail = "", ""
    stages = [("primary", primary)]
    if healing:
        stages.extend(
            [
                ("repair", primary),
                (
                    "fallback",
                    telemetry.option("fallback") or model.fallback_model(primary),
                ),
            ]
        )
    for stage, name in stages:
        if stage == "repair" and outcome != "malformed":
            continue
        timeout = min(CALL_TIMEOUT, deadline - time.monotonic())
        if timeout <= 0:
            errors.append("Diagnosis deadline exhausted")
            break
        selected_prompt = prompt
        if stage == "repair":
            # Older pinned requests predate the repair instruction.
            instruction = prompt.repair or load_prompt(prompt.version).repair
            selected_prompt = prompt.model_copy(
                update={
                    "system": f"{prompt.system}\n{instruction}\nSchema error: {detail}."
                }
            )
        # Targeted faults must neither open nor reset a real provider circuit.
        injected = stage == "primary" and telemetry.option("fault") in (
            "unavailable",
            "malformed",
        )
        row = _reserve(db, run_id, stage, name, endpoint, healing and not injected)
        outcome, detail = row["outcome"], row["detail"]
        model_span = None
        if outcome == "started":
            started = time.monotonic()
            try:
                with span("model." + stage, "LLM", model=name):
                    model_span = telemetry.active_span()
                    telemetry.begin_attempt(stage, name)
                    telemetry.capture(span_id=model_span)
                    if (
                        stage == "primary"
                        and telemetry.option("fault") == "unavailable"
                    ):
                        telemetry.capture(injected=True)
                        raise ConnectionError("Injected primary outage")
                    review = model.review(
                        db, run_id, name, evidence, selected_prompt, priors, timeout
                    )
            except Exception as exc:  # noqa: BLE001 -- classify a single provider call
                outcome, detail = _failure(exc)
                _finish(
                    db,
                    row,
                    endpoint,
                    outcome,
                    detail,
                )
                telemetry.capture(
                    validation_status=outcome,
                    error_message=detail,
                    latency_ms=(time.monotonic() - started) * 1000,
                )
            else:
                _finish(db, row, endpoint, "ok", "", review)
                latency = (time.monotonic() - started) * 1000
                telemetry.capture(validation_status="ok", latency_ms=latency)
                telemetry.emit(
                    "model_completed",
                    span_id=model_span,
                    stage=stage,
                    model=name,
                    outcome="ok",
                    duration_ms=latency,
                    input_tokens=review.input_tokens,
                )
                return review
        telemetry.emit(
            "model_completed",
            span_id=model_span,
            stage=stage,
            model=name,
            outcome=outcome,
            error=detail,
            duration_ms=max(0, time.time() - row["started_at"]) * 1000,
        )
        errors.append(f"{stage} {name}: {detail}")
        if outcome in ("rejected", "interrupted"):
            break
    raise ValueError(". ".join(errors))
