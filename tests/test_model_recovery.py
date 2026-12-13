from collections.abc import Callable
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest.mock import Mock

import pytest

from copilot import model, model_recovery
from copilot.db import open_db
from copilot.operations.fixtures import load_scenario
from copilot.operations.investigation import investigate
from copilot.operations.retries import FaultPolicy
from copilot.prompt import load_prompt
from copilot.workflow import report, start

PRIMARY, FALLBACK = model.MODELS
VALID = model.Findings(
    cause_evidence_id="log-04",
    file_evidence_id="file-02",
    runbook_id="RB-07",
    prior_run_ids=[],
    recommendation="rerun_job",
)


def response(content: str) -> SimpleNamespace:
    return SimpleNamespace(
        usage=SimpleNamespace(prompt_tokens=123),
        choices=[SimpleNamespace(message=SimpleNamespace(content=content))],
    )


@pytest.fixture
def provider(monkeypatch: pytest.MonkeyPatch) -> Mock:
    monkeypatch.setenv("LITELLM_LOCAL_MODEL_COST_MAP", "True")
    import litellm

    call = Mock()
    monkeypatch.setattr(litellm, "completion", call)
    return call


@pytest.fixture
def run_case(tmp_path: Path) -> Callable[..., dict[str, Any]]:
    def run(healing: bool = True) -> dict[str, Any]:
        with open_db(tmp_path / "app.db") as db:
            rid = start(
                db,
                load_scenario("SC-01"),
                ollama_model=PRIMARY,
                prompt_version="v2",
                policy=FaultPolicy(healing=healing),
            )
            return report(db, rid)

    return run


def attempts(run: dict[str, Any]) -> list[dict[str, Any]]:
    return [e["data"] for e in run["events"] if e["event"] == "model_attempt"]


def test_only_one_repair_then_check_fallback_and_replay(
    provider: Mock, run_case: Callable[..., dict[str, Any]], tmp_path: Path
) -> None:
    provider.side_effect = [
        response('{"'),
        response("{}"),
        response(VALID.model_dump_json()),
    ]
    run = run_case()
    assert [(a["stage"], a["outcome"]) for a in attempts(run)] == [
        ("primary", "malformed"),
        ("repair", "malformed"),
        ("fallback", "ok"),
    ]
    assert run["status"] == "awaiting_approval" and not run["snapshot"]["receipts"]
    calls = [call.kwargs for call in provider.call_args_list]
    assert [c["model"] for c in calls] == [
        "ollama_chat/" + name for name in (PRIMARY, PRIMARY, FALLBACK)
    ]
    assert calls[0]["messages"] == calls[2]["messages"]
    assert "json_invalid" in calls[1]["messages"][0]["content"]
    assert all(c["num_retries"] == 0 for c in calls)
    for call in calls:
        fields = call["response_format"]["json_schema"]["schema"]["properties"]
        assert fields["file_evidence_id"]["enum"] == ["file-02"]
        assert fields["runbook_id"]["enum"] == ["RB-07"]
        assert fields["recommendation"]["enum"] == ["rerun_job", "escalate"]
    with open_db(tmp_path / "app.db") as db:
        replay = model_recovery.diagnose(
            db,
            run["run_id"],
            PRIMARY,
            investigate(load_scenario("SC-01")),
            load_prompt("v2"),
            True,
        )
    assert replay.model == FALLBACK and provider.call_count == 3


def test_no_healing_and_semantic_validation(
    provider: Mock, run_case: Callable[..., dict[str, Any]]
) -> None:
    provider.side_effect = [
        response("{}"),
        response(
            VALID.model_copy(update={"file_evidence_id": "file-01"}).model_dump_json()
        ),
    ]
    disabled = run_case(False)
    semantic = run_case()
    assert [(a["outcome"], a["circuit"]) for a in attempts(disabled)] == [
        ("malformed", "disabled")
    ]
    assert [(a["stage"], a["outcome"]) for a in attempts(semantic)] == [
        ("primary", "rejected")
    ]
    for run in (disabled, semantic):
        assert run["status"] == "escalated" and run["proposal"] is None
        assert run["snapshot"]["receipts"] == []


def test_primary_only_ignores_unused_fallback(
    provider: Mock,
    run_case: Callable[..., dict[str, Any]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("FALLBACK_MODEL", PRIMARY)
    provider.return_value = response(VALID.model_dump_json())
    assert run_case(False)["status"] == "awaiting_approval"
    assert provider.call_count == 1


def test_persistent_cooldown_probe_and_reset(
    provider: Mock,
    run_case: Callable[..., dict[str, Any]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    now = 1000.0
    clock = SimpleNamespace(time=lambda: now, monotonic=lambda: now)
    monkeypatch.setattr(model_recovery, "time", clock)
    provider.side_effect = TimeoutError("local service timed out")
    for _ in range(2):
        assert [a["circuit"] for a in attempts(run_case())] == ["closed", "closed"]
    assert [a["circuit"] for a in attempts(run_case())] == ["opened", "opened"]
    now += 29
    assert [a["outcome"] for a in attempts(run_case())] == ["skipped", "skipped"]
    assert provider.call_count == 6
    now += 1
    provider.side_effect = [
        TimeoutError("probe failed"),
        response(VALID.model_dump_json()),
    ]
    recovered = run_case()
    assert [(a["model"], a["circuit"]) for a in attempts(recovered)] == [
        (PRIMARY, "reopened"),
        (FALLBACK, "probe_closed"),
    ]
    assert recovered["status"] == "awaiting_approval"
    provider.side_effect = [response(VALID.model_dump_json())]
    assert [a["circuit"] for a in attempts(run_case())] == ["open", "closed"]
    assert provider.call_count == 9


def test_exhaustion_on_fallback_malformed(
    provider: Mock, run_case: Callable[..., dict[str, Any]]
) -> None:
    provider.side_effect = [TimeoutError("primary unavailable"), response("{}")]
    run = run_case()
    assert [(a["stage"], a["outcome"]) for a in attempts(run)] == [
        ("primary", "transient"),
        ("fallback", "malformed"),
    ]
    assert run["status"] == "escalated" and run["proposal_id"] is None
    assert (
        run["snapshot"]["settlement"]["settled"] == 0
        and not run["snapshot"]["receipts"]
    )
