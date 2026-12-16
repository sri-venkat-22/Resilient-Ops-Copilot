"""Contracts for the simulation console and its isolated benchmark worker."""

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest.mock import Mock

import httpx
import pytest
from fastapi.testclient import TestClient

from copilot.db import open_db
from copilot.operations.fixtures import load_scenario
from copilot.operations.retries import FaultPolicy
from copilot.web import catalog
from copilot.web.app import create_app
from copilot.web.auth import create_user
from copilot.web.benchmarks import Benchmark
from copilot.workflow import decide, enqueue, report, work
from evaluation.background import advance, case, plan

API = "/api/v1"


def login(client: TestClient, role: str = "operator") -> dict[str, str]:
    response = client.post(API + "/sessions", json={"username": role, "password": "pw"})
    assert response.status_code == 200
    return {
        "X-CSRF-Token": response.json()["csrf_token"],
        "Idempotency-Key": "console-1",
    }


@pytest.fixture
def store(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setenv("EXTERNAL_WORKER", "1")
    monkeypatch.setenv("EXTERNAL_BENCHMARK", "1")
    path = tmp_path / "app.db"
    with open_db(path) as db:
        for role in ("operator", "auditor"):
            create_user(db, role, "pw", role)
    return path


def test_console_routes_stream_and_restart(
    store: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("PRIMARY_MODEL", "qwen2.5:3b")
    with TestClient(create_app(store)) as client:
        anonymous = client.get(API + "/sessions/current?optional=true")
        assert anonymous.status_code == 200 and anonymous.json() is None
        assert anonymous.headers["cache-control"] == "no-store"
        for route in (
            "models",
            "scenarios/SC-01",
            "runbooks",
            "prompts",
            "memory",
            "dashboard/stats",
            "evaluations",
            "sessions/current",
        ):
            assert client.get(API + "/" + route).status_code == 401
        headers = login(client)
        assert (
            client.get(API + "/sessions/current").json()["csrf"]
            == headers["X-CSRF-Token"]
        )
        assert len(client.get(API + "/runbooks").json()) == 8
        assert len(client.get(API + "/prompts").json()) == 2
        for item in client.get(API + "/scenarios").json():
            assert "file_arrives_on_check" not in item
            assert not ({"expected_action", "terminal_status"} & item.keys())
            assert client.get(API + "/scenarios/" + item["scenario_id"]).json() == item
            assert (
                client.get(API + "/runbooks/" + item["runbook_id"]).status_code == 200
            )
        runs = API + "/runs"
        body = {"scenario_id": "SC-01", "model": None, "fault": "interrupt"}
        response = client.post(runs, headers=headers, json=body)
        assert response.status_code == 202
        rid = response.json()["run_id"]
        url = runs + "/" + rid
        assert (
            client.post(
                runs, headers=headers, json={**body, "fault": "none"}
            ).status_code
            == 409
        )
        with open_db(store) as db:
            work(db, rid)
        assert client.get(url).json()["status"] == "investigating"
        with open_db(store) as db:
            work(db, rid)
        item = client.get(url).json()
        assert (
            item["config"]["model"] is None and item["config"]["fault"] == "interrupt"
        )
        assert len(client.get(url + "/tools").json()) == 7
        assert client.get(API + "/dashboard/stats").json()["counts"] == {
            "awaiting_approval": 1
        }
        p = item["proposal"]
        decision = dict(decision="approve", hash=p["hash"], proposal_id=p["id"])
        for _ in range(2):
            assert (
                client.post(
                    url + "/decisions", headers=headers, json=decision
                ).status_code
                == 202
            )
        with open_db(store) as db:
            work(db, rid)
        final = client.get(url).json()
        assert len(final["receipts"]) == len(final["decisions"]) == 1
        assert final["snapshot"]["settlement"]["settled"] == 1240
        events = client.get(url + "/events").json()
        assert {
            "stage_started",
            "stage_completed",
            "worker_interrupted",
            "checkpoint_resumed",
            "checkpoint",
            "tool_started",
            "tool_completed",
            "prerequisites_checked",
            "verify",
        } <= {e["kind"] for e in events}
        stream = client.get(
            url + "/stream?after=1", headers={"Last-Event-ID": str(events[-4]["id"])}
        )
        assert stream.headers["content-type"].startswith("text/event-stream")
        assert [
            json.loads(line[6:])
            for line in stream.text.splitlines()
            if line.startswith("data: {") and line != "data: {}"
        ] == events[-3:]
        assert client.get(API + "/dashboard/stats").json()["recovery"] == 1
        assert client.get(API + "/memory").json()["verified"][0]["run_id"] == rid
        assert client.get(url + "/llm-exchanges").json() == []
        assert client.get(runs + "?active=true").json() == []
        auditor = login(client, "auditor")
        assert client.get(url + "/llm-exchanges").status_code == 403
        assert (
            client.post(
                API + "/evaluations", headers=auditor, json={"mode": "baseline"}
            ).status_code
            == 403
        )


@pytest.mark.parametrize(
    "fault,healing,expected,count",
    [
        ("missing", True, "escalated", 0),
        ("changed", True, "escalated", 0),
        ("incomplete", True, "escalated", 1),
        ("timeout", False, "escalated", 0),
        ("temporary", True, "resolved", 1),
    ],
)
def test_synthetic_faults(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    fault: str,
    healing: bool,
    expected: str,
    count: int,
) -> None:
    monkeypatch.setattr("copilot.operations.retries.time.sleep", lambda _: None)
    with open_db(tmp_path / "app.db") as db:
        rid = enqueue(
            db,
            load_scenario("SC-01"),
            policy=FaultPolicy(healing=healing),
            options={"console": True, "fault": fault},
        )
        work(db, rid)
        result = report(db, rid)
        if result["status"] == "awaiting_approval":
            decide(db, rid, str(result["proposal_id"]), "approve", "simulation")
        final = report(db, rid)
        assert final["status"] == expected
        snapshot: Any = final["snapshot"]
        assert len(snapshot["receipts"]) == count
        if fault == "incomplete":
            assert snapshot["settlement"]["settled"] == 1239


@pytest.mark.parametrize(
    "fault,stage", [("unavailable", "fallback"), ("malformed", "repair")]
)
def test_fault_capture_and_retention(
    store: Path, monkeypatch: pytest.MonkeyPatch, fault: str, stage: str
) -> None:
    monkeypatch.setenv("LITELLM_LOCAL_MODEL_COST_MAP", "True")
    import litellm

    monkeypatch.setattr(
        catalog,
        "models",
        lambda: dict(available=["qwen2.5:3b", "qwen2.5:1.5b"], memory=False),
    )
    monkeypatch.setattr(httpx, "post", Mock(side_effect=httpx.ConnectError("Offline")))
    valid = '{"cause_evidence_id":"log-04","file_evidence_id":"file-02","recommendation":"rerun_job","runbook_id":"RB-07","prior_run_ids":[]}'
    completion = Mock(
        return_value=SimpleNamespace(
            usage=SimpleNamespace(prompt_tokens=200),
            choices=[SimpleNamespace(message=SimpleNamespace(content=valid))],
        )
    )
    monkeypatch.setattr(litellm, "completion", completion)
    with TestClient(create_app(store)) as client:
        headers = login(client)
        body = {
            "scenario_id": "SC-01",
            "model": "qwen2.5:1.5b",
            "fallback": "qwen2.5:3b",
            "fault": fault,
            "memory": False,
            "capture": True,
        }
        assert (
            client.post(
                API + "/runs", headers=headers, json={**body, "memory": True}
            ).status_code
            == 422
        )
        rid = client.post(API + "/runs", headers=headers, json=body).json()["run_id"]
        url = API + "/runs/" + rid
        with open_db(store) as db:
            work(db, rid)
        detail = client.get(url).json()
        assert detail["config"]["fallback"] == body["fallback"]
        assert detail["status"] == "awaiting_approval"
        captures = client.get(url + "/llm-exchanges").json()
        assert [c["stage"] for c in captures] == ["primary", stage]
        assert all(c["trace_id"] == detail["trace_id"] for c in captures)
        assert (
            captures[1]["payload"]["parsed_findings"]["recommendation"] == "rerun_job"
        )
        if fault == "malformed":
            assert captures[0]["payload"]["raw_response"] == '{"invalid":'
        else:
            assert completion.call_args.kwargs["model"] == "ollama_chat/qwen2.5:3b"
        assert "system_prompt" not in client.get(url + "/events").text
        with open_db(store) as db, db:
            db.execute("UPDATE llm_exchanges SET created_at=1")
        assert not client.get(url + "/llm-exchanges").json()


def test_background_matrix_and_isolation(store: Path) -> None:
    matrix = plan({"mode": "matrix", "model": "qwen2.5:3b"})
    assert len(matrix) == 100 and {c["variant"] for c in matrix} == set("ABCDE")
    for mode in ("source", "models", "memory", "prompt", "healing", "rate"):
        pair = plan(dict(mode=mode, scenario_id="SC-01", model="qwen2.5:3b", rate=0.4))
        assert len(pair) == 2 and pair[0]["variant"] != pair[1]["variant"]
    with TestClient(create_app(store)) as client:
        headers = login(client)
        job = client.post(
            API + "/evaluations",
            json={"mode": "baseline", "scenario_id": "SC-01"},
            headers=headers,
        ).json()["id"]
        assert advance(store)
        results = client.get(API + "/evaluations/" + job).json()
        assert results["status"] == "completed" and results["results"][0]["passed"]
        assert client.get(API + "/runs").json() == []
        with open_db(store) as db:
            assert not db.execute("SELECT * FROM decisions").fetchall()


def test_faulted_matrix_retries_the_same_reads_and_preserves_the_control(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("copilot.operations.retries.time.sleep", lambda _: None)
    config = Benchmark(mode="matrix", model="qwen2.5:3b").model_dump()
    current = plan(config)
    control = plan({**config, "matrix_reads": "linked"})
    assert control == plan({"mode": "matrix", "model": config["model"]})
    assert len(current) == len(control) == 100
    recovered = 0
    receipts = 0
    for new, old in zip(current, control, strict=True):
        assert {**old, "retry_reads": True} == new
        if new["variant"] != "D":
            continue
        assert new["seed"] == 42 and new["rate"] == 0.3 and not new["healing"]
        # Exercise the real tools, graph, approval, writes and grader offline.
        before = case({**old, "model": None})
        after = case({**new, "model": None})
        assert before["read_limit"] == 1 and before["retries"] == 0
        assert after["read_limit"] == 6
        assert after["passed"] and after["integrity"] and not after["duplicates"]
        assert after["receipts"] == len(after["writes"]) <= 1
        receipts += after["receipts"]
        assert len(after["tools"]) >= len(before["tools"])
        for failed, retried in zip(before["tools"], after["tools"], strict=False):
            for k in ("tool", "call", "attempt", "outcome"):
                assert failed[k] == retried[k]
        if not before["passed"]:
            assert before["tools"][-1]["outcome"] == "timeout"
            assert not before["receipts"] and after["retry_successes"]
            recovered += 1
    assert recovered == 17 and receipts == 15


def test_matrix_submission_saves_the_read_policy(
    store: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        "copilot.web.benchmarks.models",
        lambda: {"available": ["qwen2.5:3b", "qwen2.5:1.5b"], "memory": True},
    )
    with TestClient(create_app(store)) as client:
        headers = login(client)
        endpoint = API + "/evaluations"
        request = {"mode": "matrix", "model": "qwen2.5:3b"}
        for extra, expected in (
            ({}, "bounded"),
            ({"matrix_reads": "linked"}, "linked"),
        ):
            response = client.post(endpoint, headers=headers, json={**request, **extra})
            job = client.get(endpoint + "/" + response.json()["id"]).json()
            assert job["total"] == 100 and job["config"]["matrix_reads"] == expected
        invalid = client.post(
            endpoint, headers=headers, json={**request, "matrix_reads": "infinite"}
        )
        assert invalid.status_code == 422


def test_read_retries_do_not_enable_model_repair_or_writes(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("copilot.operations.retries.time.sleep", lambda _: None)
    settings = dict(mode="matrix", matrix_reads="bounded", model="qwen2.5:3b")
    target = next(
        s for s in plan(settings) if s["variant"] == "D" and s["scenario_id"] == "SC-01"
    )
    monkeypatch.setenv("LITELLM_LOCAL_MODEL_COST_MAP", "True")
    import litellm

    provider = Mock(side_effect=TimeoutError())
    monkeypatch.setattr(httpx, "post", Mock(side_effect=httpx.ConnectError("Offline")))
    monkeypatch.setattr(litellm, "completion", provider)
    result = case({**target, "memory": False})
    assert result["retry_successes"] and result["model_attempts"] == 1
    assert not result["passed"] and not result["fallback"]
    assert result["status"] == "escalated" and not result["receipts"]
    provider.assert_called_once()
    outage = case({**target, "rate": 1.0})
    assert not outage["passed"] and outage["status"] == "escalated"
    assert outage["retries"] == 5 and not outage["model_attempts"]
    assert not outage["writes"] and not outage["receipts"]
    provider.assert_called_once()


def test_retry_override_rechecks_prerequisites_after_approval(
    store: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("copilot.operations.retries.time.sleep", lambda _: None)
    with TestClient(create_app(store)) as client:
        headers = login(client)
        body = dict(
            scenario_id="SC-01",
            fault="changed",
            seed=42,
            fault_rate=0.3,
            healing=False,
            retry_reads=True,
            model=None,
        )
        url = API + "/runs"
        rid = client.post(url, headers=headers, json=body).json()["run_id"]
        changed = client.post(url, headers=headers, json={**body, "retry_reads": False})
        assert changed.status_code == 409
        with open_db(store) as db:
            work(db, rid)
        item = client.get(url + "/" + rid).json()
        assert item["config"]["retry_reads"] and not item["config"]["healing"]
        assert item["status"] == "awaiting_approval" and not item["receipts"]
        with open_db(store) as db:
            decide(db, rid, item["proposal"]["id"], "approve", "operator")
            final: dict[str, Any] = report(db, rid)
        assert final["status"] == "escalated"
        assert "Live prerequisites changed" in final["summary"]
        assert final["snapshot"]["receipts"] == []


def test_retry_uses_pinned_models_when_ollama_is_offline(
    store: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("PRIMARY_MODEL", "qwen2.5:3b")
    inventory = Mock(
        return_value={"available": ["qwen2.5:1.5b", "qwen2.5:3b"], "memory": True}
    )
    monkeypatch.setattr(catalog, "models", inventory)
    with TestClient(create_app(store)) as client:
        headers = login(client)
        body = {"scenario_id": "SC-06"}
        first = client.post(API + "/runs", headers=headers, json=body)
        assert first.status_code == 202
        monkeypatch.delenv("PRIMARY_MODEL")
        inventory.return_value = {"available": [], "memory": False}
        replay = client.post(API + "/runs", headers=headers, json=body)
        assert replay.status_code == 202 and replay.json() == first.json()
        changed = client.post(API + "/runs", headers=headers, json={**body, "seed": 10})
        assert changed.status_code == 409 and inventory.call_count == 1
        assert len(client.get(API + "/runs").json()) == 1
        detail = client.get(API + "/runs/" + first.json()["run_id"]).json()
        assert detail["config"]["model"] == "qwen2.5:3b"
        assert (
            detail["initial_settlement"]
            == load_scenario("SC-06").settlement.settled
            > 0
        )


@pytest.mark.parametrize("choice", ["approve", "reject"])
def test_pending_repoll_does_not_resume_and_write_has_one_span(
    store: Path, choice: str
) -> None:
    with open_db(store) as db:
        rid = enqueue(db, load_scenario("SC-01"), options={"console": True})
        work(db, rid)
        initial = report(db, rid)
        work(db, rid)
        assert report(db, rid) == initial
        pid = str(initial["proposal_id"])
        decide(db, rid, pid, "approve" if choice == "approve" else "reject", "tester")
        work(db, rid)
        events = report(db, rid)["events"]
        assert isinstance(events, list)
        assert sum(e["event"] == "checkpoint_resumed" for e in events) == 1
        assert (
            sum(
                e["event"] == "stage_started" and e["data"]["stage"] == "collect"
                for e in events
            )
            == 1
        )
        writes = [e["data"] for e in events if e["event"] == "rerun_job"]
        if choice == "approve":
            assert len(writes) == 1
            assert writes[0]["proposal_id"] == pid and writes[0]["duration_ms"] >= 0
            assert len(writes[0]["span_id"]) == 16
            assert writes[0]["argument"] == {"job_id": "settlement-nightly"}
            assert writes[0]["output"]["settlement"]["settled"] == 1240
        else:
            assert not writes and not db.execute("SELECT * FROM receipts").fetchall()


def test_no_capture_keeps_timing_without_bodies(
    store: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from copilot import telemetry

    monkeypatch.setenv("LITELLM_LOCAL_MODEL_COST_MAP", "True")
    with open_db(store) as db:
        rid = enqueue(
            db, load_scenario("SC-01"), options={"console": True, "capture": False}
        )
        with telemetry.observe(db, rid):
            telemetry.begin_attempt("primary", "qwen2.5:3b")
            with telemetry.transport(10) as kw:
                client = kw["client"].client
                response = httpx.Response(
                    200,
                    json={
                        "eval_duration": 20_000_000,
                        "message": {"content": "private body"},
                    },
                )
                for receive in client.event_hooks["response"]:
                    receive(response)
        events = report(db, rid)["events"]
        assert isinstance(events, list)
        assert events[-1]["data"]["timing_ms"] == {"generation": 20}
        assert "private body" not in json.dumps(events)
        assert not db.execute("SELECT * FROM llm_exchanges").fetchall()


def test_benchmark_restart_and_metrics(
    store: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    with TestClient(create_app(store)) as client:
        headers = login(client)
        url = API + "/evaluations"
        rid = client.post(
            url,
            headers=headers,
            json={"mode": "rate", "scenario_id": "SC-01", "rate": 1.0},
        ).json()["id"]
        url += "/" + rid
        assert advance(store)
        progress = client.get(url).json()
        assert progress["done"] == 1 and progress["status"] == "running"
        row = progress["results"][0]
        assert row["recommendation"] == "rerun_job" and row["integrity"]
        assert row["receipts"] == len(row["writes"]) == 1
    with TestClient(create_app(store)) as restarted:
        login(restarted)
        assert advance(store)
        completed = restarted.get(url).json()
        assert completed["results"][0] == row and completed["status"] == "completed"
        failed = completed["results"][1]
        assert not failed["passed"] and not failed["blocked"]
        assert (
            failed["integrity"] and not failed["duplicates"] and not failed["receipts"]
        )
        assert failed["retries"] == 5 and failed["retry_successes"] == 0
        assert restarted.get(API + "/runs").json() == []
    # Compare a policy mismatch against an unavailable model. Only the former proposed a write.
    monkeypatch.setenv("LITELLM_LOCAL_MODEL_COST_MAP", "True")
    import litellm

    monkeypatch.setattr(httpx, "post", Mock(side_effect=httpx.ConnectError("Offline")))
    settings = plan(
        {"mode": "baseline", "model": "qwen2.5:3b", "scenario_id": "SC-02"}
    )[0]
    settings.update(memory=False, healing=False)
    fixture = load_scenario("SC-02")
    content = json.dumps(
        dict(
            cause_evidence_id=fixture.logs[-1].evidence_id,
            file_evidence_id="file-02",
            runbook_id="RB-07",
            prior_run_ids=[],
            recommendation="rerun_job",
        )
    )
    provider = Mock(
        side_effect=[
            SimpleNamespace(
                usage=SimpleNamespace(prompt_tokens=200),
                choices=[SimpleNamespace(message=SimpleNamespace(content=content))],
            ),
            TimeoutError(),
        ]
    )
    monkeypatch.setattr(litellm, "completion", provider)
    bad = case(settings)
    assert bad["blocked"] and not bad["receipts"] and bad["valid"] == 1
    assert not bad["correct_recommendation"] and not bad["correct_diagnosis"]
    timeout = case(settings)
    assert not timeout["blocked"] and timeout["valid"] == 0


def test_upgrade_and_restore_a_paused_proposal(tmp_path: Path) -> None:
    from scripts.storage import backup, restore

    source = tmp_path / "before" / "app.db"
    with open_db(source) as db:
        rid = enqueue(db, load_scenario("SC-01"))
        work(db, rid)
        pid = str(report(db, rid)["proposal_id"])
        # Reproduce the pre-console schema with a populated approval queue.
        with db:
            db.execute("DROP TABLE llm_exchanges")
            db.execute("DROP TABLE evaluations")
            db.execute("PRAGMA user_version=2")
    archive = tmp_path / "archive"
    restored = tmp_path / "restored"
    backup(source, source.with_name("checkpoints.db"), archive)
    restore(archive, restored)
    with open_db(restored / "app.db") as db:
        assert db.execute("PRAGMA user_version").fetchone()[0] == 3
        assert not db.execute("SELECT * FROM llm_exchanges").fetchall()
        assert not db.execute("SELECT * FROM evaluations").fetchall()
        assert report(db, rid)["proposal_id"] == pid
        decide(db, rid, pid, "approve", "test operator")
        work(db, rid)
        assert report(db, rid)["status"] == "resolved"
        assert db.execute("SELECT count(*) FROM receipts").fetchone()[0] == 1
        assert not db.execute("PRAGMA foreign_key_check").fetchall()
    with open_db(source) as db:
        assert report(db, rid)["status"] == "awaiting_approval"
