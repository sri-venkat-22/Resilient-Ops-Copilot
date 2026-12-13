from pathlib import Path

import pytest

from copilot import model
from copilot.db import open_db
from copilot.memory import Prior, verified_reports
from copilot.operations.fixtures import load_scenario
from copilot.operations.investigation import investigate
from copilot.workflow import decide, report, start


def test_budget_and_citation_namespaces() -> None:
    evidence = investigate(load_scenario("SC-01"))
    prior = Prior(
        run_id="prior-run",
        scenario_id="SC-20",
        runbook_id="RB-07",
        summary="Delayed delivery recovered.",
    )
    context = model.build_context(evidence, [prior])
    assert context.history == [prior]
    assert context.bound <= model.INPUT_LIMIT
    findings = model.Findings(
        cause_evidence_id="log-04",
        runbook_id="RB-07",
        file_evidence_id="file-02",
        prior_run_ids=["prior-run"],
        recommendation="rerun_job",
    )
    model.validate_findings(findings, context, evidence)
    with pytest.raises(ValueError, match="observation"):
        model.validate_findings(
            findings.model_copy(update={"file_evidence_id": "prior-run"}),
            context,
            evidence,
        )
    with pytest.raises(ValueError, match="retrieved"):
        model.validate_findings(
            findings.model_copy(update={"prior_run_ids": ["unknown"]}),
            context,
            evidence,
        )
    long = prior.model_copy(update={"summary": "x" * 3000})
    trimmed = model.build_context(evidence, [long])
    assert not trimmed.history and set(trimmed.ids) == set(context.ids)
    logs = [entry.model_copy(update={"message": "€" * 2048}) for entry in evidence.logs]
    bounded = model.build_context(evidence.model_copy(update={"logs": logs}), [long])
    assert bounded.bound <= model.INPUT_LIMIT
    assert "log-04" in bounded.ids and "file-02" in bounded.ids


def test_history_requires_verified_approved_completion(tmp_path: Path) -> None:
    scenario = load_scenario("SC-20")
    with open_db(tmp_path / "memory.db") as db:
        rejected = start(db, scenario)
        reject_id = report(db, rejected)["proposal_id"]
        assert isinstance(reject_id, str)
        decide(db, rejected, reject_id, "reject", "test")
        rid = start(db, scenario)
        prop = report(db, rid)["proposal_id"]
        assert isinstance(prop, str)
        decide(db, rid, prop, "approve", "test", defer=True)
        assert verified_reports(db, "next", "RB-07") == []
        decide(db, rid, prop, "approve", "test")
        assert [r.run_id for r in verified_reports(db, "next", "RB-07")] == [rid]
        assert verified_reports(db, rid, "RB-07") == []
        assert verified_reports(db, "next", "RB-08") == []


def test_model_failure_escalates_without_proposal(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def unavailable(*args: object) -> model.ModelReview:
        raise TimeoutError("local model unavailable")

    monkeypatch.setattr(model, "review", unavailable)
    with open_db(tmp_path / "app.db") as db:
        rid = start(db, load_scenario("SC-01"), ollama_model="qwen2.5:3b")
        result = report(db, rid)
    assert result["status"] == "escalated"
    assert result["proposal_id"] is None
    assert "local model unavailable" in str(result["summary"])


def test_model_cannot_override_current_runbook(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    review = model.ModelReview(
        model="qwen2.5:3b",
        summary="Use the standby writer.",
        findings=model.Findings(
            cause_evidence_id="log-04",
            runbook_id="RB-07",
            file_evidence_id="file-02",
            prior_run_ids=[],
            recommendation="rerun_on_standby",
        ),
        retrieved=[],
        input_limit=3000,
        input_tokens=400,
        preflight_bound=2000,
    )
    monkeypatch.setattr(model, "review", lambda *args: review)
    with open_db(tmp_path / "app.db") as db:
        rid = start(db, load_scenario("SC-01"), ollama_model=review.model)
        result = report(db, rid)
    assert result["status"] == "escalated" and result["proposal_id"] is None


def test_blocked_recommendation_reports_the_failed_control(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def unverified(*args: object) -> model.ModelReview:
        raise ValueError("Provider returned an invalid diagnosis.")

    monkeypatch.setattr(model, "review", unverified)
    with open_db(tmp_path / "app.db") as db:
        rid = start(db, load_scenario("SC-10"), ollama_model="qwen2.5:3b")
        result = report(db, rid)
    assert result["status"] == "escalated" and result["proposal_id"] is None
    assert "Input checksum does not match" in str(result["summary"])


def test_ledger_reconciliation_requires_matching_live_counts() -> None:
    import json

    from copilot.operations.controls import Ledger
    from copilot.prompt import load_prompt

    evidence = investigate(load_scenario("SC-12"))
    prompt = load_prompt("v2", evidence.runbook.runbook_id)
    assert prompt.digest != load_prompt("v2").digest
    assert isinstance(evidence.control, Ledger)
    for count, verified in [(evidence.settlement.total, True), (0, False)]:
        reading = evidence.control.model_copy(update={"confirmed_trades": count})
        data = evidence.model_copy(update={"control": reading})
        context = json.loads(model.build_context(data, [], prompt).content)
        assert [entry["evidence_id"] for entry in context["alert_logs"]] == ["log-01"]
        assert all("message" not in entry for entry in context["current"])
        reconciliation = context["ledger_reconciliation"]
        assert reconciliation["completion_verified"] is verified
        assert reconciliation["evidence_ids"] == ["job-01", "batch-01", "control-01"]
