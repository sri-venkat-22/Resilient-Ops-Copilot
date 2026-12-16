"""Bounded, advisory diagnosis for local Qwen2.5 via LiteLLM and Ollama."""

import json
import os
import sqlite3
from typing import Any, Literal

import httpx
from opentelemetry import trace
from pydantic import ValidationError

from . import telemetry
from .memory import Prior, retrieve
from .operations.diagnosis import RUNBOOK_ACTIONS, ledger_confirms_completion
from .operations.fixtures import FileObservation, Job, Record, Settlement
from .operations.investigation import Investigation
from .prompt import Prompt, load_prompt

MODELS = ("qwen2.5:3b", "qwen2.5:1.5b")
INPUT_LIMIT = 3000
OUTPUT_LIMIT = 384


def fallback_model(primary: str) -> str:
    if primary not in MODELS:
        raise ValueError(f"Unsupported local model {primary!r}")
    fallback = os.environ.get("FALLBACK_MODEL") or next(
        name for name in MODELS if name != primary
    )
    if fallback not in MODELS or fallback == primary:
        raise ValueError("Choose a supported fallback distinct from the primary.")
    return fallback


class Findings(Record):
    cause_evidence_id: str
    runbook_id: str
    file_evidence_id: str
    prior_run_ids: list[str]
    recommendation: Literal[
        "rerun_job", "resume_batch", "rerun_on_standby", "resolved", "escalate"
    ]

    @property
    def evidence_ids(self) -> list[str]:
        return [self.cause_evidence_id, self.file_evidence_id]


class ModelReview(Record):
    model: str
    findings: Findings
    summary: str
    retrieved: list[Prior]
    input_limit: int
    input_tokens: int
    preflight_bound: int


class Context(Record):
    content: str
    ids: list[str]
    history: list[Prior]
    bound: int


def build_context(
    e: Investigation,
    priors: list[Prior],
    prompt: Prompt | None = None,
    input_limit: int = INPUT_LIMIT,
) -> Context:
    system = (prompt or load_prompt("v1")).system
    # Bound Qwen's byte-level BPE by UTF-8 bytes, including a conservative
    # allowance for the standard two-message Qwen2.5 chat template.
    records: list[Job | Settlement | FileObservation] = [
        e.job,
        e.settlement,
        *e.file_checks,
    ]
    current = [r.model_dump(exclude_none=True) for r in records]
    alert_logs: list[dict[str, str]] = []
    history: list[dict[str, Any]] = []
    payload: dict[str, Any] = {
        "runbook": e.runbook.model_dump(),
        "alert_logs": alert_logs,
        "current": current,
        "history": history,
    }
    if e.runbook.runbook_id == "RB-04":
        payload["ledger_reconciliation"] = {
            "completion_verified": ledger_confirms_completion(
                e.job, e.settlement, e.control
            ),
            "rule": "If completion_verified is true, report resolved. Otherwise escalate for operator investigation.",
            "evidence_ids": [e.job.evidence_id, e.settlement.evidence_id]
            + ([e.control.evidence_id] if e.control else []),
        }
    ids = [r.evidence_id for r in records]
    if e.control:
        current.append(e.control.model_dump())
        ids.append(e.control.evidence_id)

    def render() -> tuple[str, int]:
        content = json.dumps(payload, separators=(",", ":"), ensure_ascii=False)
        return content, len(content.encode()) + len(system.encode()) + 128

    if render()[1] > input_limit:
        raise ValueError(
            "Required current evidence and runbook exceed the input budget"
        )
    # Reserve every source ID first, then fit log text newest first.
    entries = []
    for log in reversed(e.logs):
        entry = {"evidence_id": log.evidence_id, "message": ""}
        alert_logs.append(entry)
        entries.append((entry, log))
        ids.append(log.evidence_id)
    if render()[1] > input_limit:
        raise ValueError("Current evidence IDs exceed the input budget")
    for entry, log in entries:
        entry["message"] = log.message
        while render()[1] > input_limit:
            entry["message"] = entry["message"][: len(entry["message"]) // 2]
    if entries and not entries[0][0]["message"]:
        raise ValueError("Current failure log cannot fit the input budget")
    included = []
    for prior in priors[:3]:
        history.append(prior.model_dump())
        if render()[1] > input_limit:
            history.pop()
            continue
        included.append(prior)
    content, bound = render()
    return Context(content=content, ids=ids, history=included, bound=bound)


def validate_findings(
    value: Findings, context: Context, evidence: Investigation
) -> None:
    if value.runbook_id != evidence.runbook.runbook_id or not set(
        value.evidence_ids
    ) <= set(context.ids):
        raise ValueError("Diagnosis cites an unknown runbook or current observation")
    visible_causes = {entry.evidence_id for entry in evidence.logs} or {
        evidence.job.evidence_id
    }
    if value.cause_evidence_id not in visible_causes:
        raise ValueError("Diagnosis cause is not from current job evidence")
    if value.file_evidence_id != evidence.file_checks[-1].evidence_id:
        raise ValueError("Diagnosis omitted the latest file observation")
    if not set(value.prior_run_ids) <= {r.run_id for r in context.history}:
        raise ValueError("Diagnosis cites an incident outside its retrieved context")


class MalformedFindings(ValueError):
    """Only structural output errors qualify for a schema repair."""


def review(
    db: sqlite3.Connection,
    run_id: str,
    model: str,
    evidence: Investigation,
    prompt: Prompt | None = None,
    priors: list[Prior] | None = None,
    timeout: float = 120.0,
) -> ModelReview:
    # Keep lightweight deterministic runs independent of model initialization.
    os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
    import litellm

    litellm.suppress_debug_info = True

    if model not in MODELS:
        raise ValueError("Supported local models are qwen2.5:3b and qwen2.5:1.5b")
    base = os.environ.get("OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/")
    prompt = prompt or load_prompt("v1", evidence.runbook.runbook_id)
    if priors is None:
        priors = retrieve(db, run_id, evidence, base)
    # Cap the requested Ollama window at the installed model's context length.
    # A deployment can also supply its measured runtime cap.
    window = min(4096, int(os.environ.get("MODEL_CONTEXT_LIMIT", "4096")))
    try:
        info = httpx.post(
            base + "/api/show", json={"model": model}, timeout=min(timeout, 2)
        )
        info.raise_for_status()
        metadata = info.json().get("model_info", {})
        maximum = metadata.get(
            metadata.get("general.architecture", "") + ".context_length"
        )
        if isinstance(maximum, int) and maximum > 0:
            window = min(window, maximum)
    except httpx.HTTPError:
        pass  # The inference call handles provider availability and retry classification.
    input_limit = min(INPUT_LIMIT, window - OUTPUT_LIMIT)
    context = build_context(evidence, priors, prompt, input_limit)
    schema = Findings.model_json_schema()
    schema["properties"]["cause_evidence_id"]["enum"] = [
        log.evidence_id for log in evidence.logs if log.evidence_id in context.ids
    ] or [evidence.job.evidence_id]
    schema["properties"]["file_evidence_id"]["enum"] = [
        evidence.file_checks[-1].evidence_id
    ]
    schema["properties"]["runbook_id"]["enum"] = [evidence.runbook.runbook_id]
    if evidence.runbook.runbook_id == "RB-04":
        # Ledger reconciliation is a read-only runbook with two possible outcomes.
        schema["properties"]["recommendation"]["enum"] = ["resolved", "escalate"]
        schema["properties"]["recommendation"]["description"] = (
            "Choose resolved when the job succeeded and the ledger, settled count "
            "and total agree. Choose escalate for a discrepancy."
        )
    else:
        action = RUNBOOK_ACTIONS.get(evidence.runbook.runbook_id)
        schema["properties"]["recommendation"]["enum"] = (
            [action, "escalate"] if action else ["escalate"]
        )
    if context.history:
        schema["properties"]["prior_run_ids"]["items"]["enum"] = [
            r.run_id for r in context.history
        ]
    else:
        schema["properties"]["prior_run_ids"]["maxItems"] = 0
    telemetry.emit(
        "prompt_context",
        stage=telemetry.attempt(),
        included=[p.run_id for p in context.history],
        bound=context.bound,
        input_limit=input_limit,
    )
    telemetry.capture(
        system_prompt=prompt.system,
        user_prompt=context.content,
        prompt_hash=prompt.digest,
        schema=schema,
        memory=[p.model_dump() for p in context.history],
        input_limit=input_limit,
        preflight_bound=context.bound,
    )
    if telemetry.option("fault") == "malformed" and telemetry.attempt() == "primary":
        telemetry.capture(raw_response='{"invalid":', injected=True)
        raise MalformedFindings("Injected invalid JSON")
    with telemetry.transport(timeout) as transport:
        response = litellm.completion(
            model="ollama_chat/" + model,
            api_base=base,
            messages=[
                {"role": "system", "content": prompt.system},
                {"role": "user", "content": context.content},
            ],
            temperature=0,
            seed=19,
            num_ctx=window,
            max_tokens=OUTPUT_LIMIT,
            timeout=timeout,
            num_retries=0,
            response_format={
                "type": "json_schema",
                "json_schema": {
                    "name": "diagnosis",
                    "schema": schema,
                },
            },
            stream=False,
            **transport,
        )
    active_span = trace.get_current_span()
    for field, key in (
        ("prompt_tokens", "prompt"),
        ("completion_tokens", "completion"),
        ("total_tokens", "total"),
    ):
        count = getattr(response.usage, field, None)
        if isinstance(count, int):
            active_span.set_attribute("llm.token_count." + key, count)
    tokens = response.usage.prompt_tokens
    telemetry.emit(
        "model_usage",
        stage=telemetry.attempt(),
        input_tokens=tokens,
        output_tokens=getattr(response.usage, "completion_tokens", 0),
    )
    if not isinstance(tokens, int) or not 0 < tokens <= context.bound <= input_limit:
        raise ValueError("Invalid or over-budget Ollama prompt usage")
    content = response.choices[0].message.content if response.choices else None
    if not isinstance(content, str):
        raise MalformedFindings("Missing JSON response text")
    try:
        findings = Findings.model_validate_json(content)
    except ValidationError as exc:
        issue = exc.errors(include_input=False, include_url=False)[0]
        field = next(
            (key for key in Findings.model_fields if (key,) == issue["loc"]), "response"
        )
        raise MalformedFindings(f"{field} ({issue['type']})") from exc
    telemetry.emit("schema_validated", stage=telemetry.attempt())
    telemetry.capture(parsed_findings=findings.model_dump())
    validate_findings(findings, context, evidence)
    # Resolve the model's selected citations against the current incident. Prior
    # outcomes cannot supply a completion status for a pending proposal.
    cause = next(
        (
            log.message
            for log in evidence.logs
            if log.evidence_id == findings.cause_evidence_id
        ),
        f"Job status is {evidence.job.status}.",
    )
    latest = evidence.file_checks[-1]
    summary = (
        f"[{findings.cause_evidence_id}] {cause} [{latest.evidence_id}] "
        f"{latest.name} is {'present' if latest.present else 'absent'}. "
        f"[{evidence.settlement.evidence_id}] {evidence.settlement.settled:,} of "
        f"{evidence.settlement.total:,} trades settled at diagnosis."
    )
    return ModelReview(
        model=model,
        summary=summary,
        findings=findings,
        retrieved=context.history,
        input_limit=input_limit,
        input_tokens=tokens,
        preflight_bound=context.bound,
    )
