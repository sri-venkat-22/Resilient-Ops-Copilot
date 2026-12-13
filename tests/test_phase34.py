import json
import sqlite3
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient

from copilot import incident
from copilot.db import open_db
from copilot.memory import verified_reports
from copilot.operations.fixtures import load_scenario
from copilot.web.app import create_app
from copilot.web.auth import create_user, digest
from copilot.workflow import decide, enqueue, report, start, work

API = "/api/v1"


def test_concurrent_first_open(tmp_path: Path) -> None:
    barrier = Barrier(6)

    def initialize(path: Path) -> tuple[int, str]:
        barrier.wait(timeout=10)
        with open_db(path) as db:
            return (
                db.execute("PRAGMA user_version").fetchone()[0],
                db.execute("PRAGMA journal_mode").fetchone()[0],
            )

    with ThreadPoolExecutor(6) as pool:
        for index in range(4):
            assert (
                list(pool.map(initialize, [tmp_path / f"{index}.db"] * 6))
                == [(2, "wal")] * 6
            )


def wait_for(client: TestClient, path: str, status: str) -> dict[str, Any]:
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        response = client.get(path)
        assert response.status_code == 200
        detail: dict[str, Any] = response.json()
        if detail["status"] == status:
            return detail
        time.sleep(0.025)
    pytest.fail(f"{path} did not reach {status}: {detail}")


def test_api_lifecycle_and_revisions(tmp_path: Path) -> None:
    path = tmp_path / "app.db"
    with open_db(path) as db:
        create_user(db, "operator", "test", "operator")
        create_user(db, "reviewer", "test", "auditor")
    with TestClient(create_app(path), base_url="https://testserver") as client:
        assert client.get(API + "/health/live").status_code == 200
        assert client.get(API + "/health/ready").status_code == 200
        assert client.get(API + "/scenarios").status_code == 401
        credentials = {"username": "operator", "password": "test"}
        assert (
            client.post(
                API + "/sessions",
                headers={"Origin": "https://other.test"},
                json=credentials,
            ).status_code
            == 403
        )
        login = client.post(API + "/sessions", json=credentials)
        cookie = login.headers["set-cookie"].lower()
        assert all(flag in cookie for flag in ("httponly", "secure", "samesite=strict"))
        token = login.json()["csrf_token"]
        with open_db(path) as db:
            assert db.execute("SELECT csrf_hash FROM sessions").fetchone()[0] == digest(
                token
            )
        headers = {"X-CSRF-Token": token, "Idempotency-Key": "incident-1"}
        runs = API + "/runs"
        body = {"scenario_id": "SC-14", "seed": 42, "prompt_version": "v2"}
        assert (
            client.post(runs, headers={"Idempotency-Key": "x"}, json=body).status_code
            == 403
        )
        assert (
            client.post(
                runs, headers=headers, json={**body, "healing": "false"}
            ).status_code
            == 422
        )
        assert (
            client.post(
                runs, headers=headers, json={**body, "scenario_id": "SC-99"}
            ).status_code
            == 404
        )
        with ThreadPoolExecutor(2) as pool:
            pending = [
                pool.submit(client.post, runs, json=body, headers=headers)
                for _ in range(2)
            ]
            first, replay = [f.result() for f in pending]
        assert first.status_code == replay.status_code == 202
        assert first.json() == replay.json() and first.json()["status"] == "queued"
        assert (
            client.post(runs, headers=headers, json={**body, "seed": 43}).status_code
            == 409
        )
        rid = first.json()["run_id"]
        url = f"{runs}/{rid}"
        assert client.get(url + "/report").status_code == 404
        old = wait_for(client, url, "awaiting_approval")["proposal"]
        assert (
            old["revision"] == 1
            and old["runbook_id"] == "RB-05"
            and old["evidence_ids"]
        )
        assert len(old["hash"]) == 71
        decision = {
            "proposal_id": old["id"],
            "hash": old["hash"],
            "decision": "approve",
        }
        endpoint = url + "/decisions"
        assert (
            client.post(
                endpoint,
                headers=headers,
                json={**decision, "hash": "sha256:" + "0" * 64},
            ).status_code
            == 409
        )
        assert (
            client.post(
                endpoint, headers=headers, json={**decision, "actor_id": "fake"}
            ).status_code
            == 422
        )
        with open_db(path) as db, db:
            db.execute(
                """UPDATE resources SET state_json=json_set(state_json,'$.standby_name','alternate'),version=version+1
                          WHERE run_id=? AND kind='dependency'""",
                (rid,),
            )
        assert client.post(endpoint, headers=headers, json=decision).status_code == 202
        new = wait_for(client, url, "awaiting_approval")["proposal"]
        assert new["revision"] == 2 and new["hash"] != old["hash"]
        with open_db(path) as db:
            assert not db.execute("SELECT * FROM receipts").fetchall()
        assert client.post(endpoint, headers=headers, json=decision).status_code == 409
        decision.update(proposal_id=new["id"], hash=new["hash"])
        assert client.post(endpoint, headers=headers, json=decision).status_code == 202
        wait_for(client, url, "resolved")
        assert client.post(endpoint, headers=headers, json=decision).status_code == 202
        assert (
            client.post(
                endpoint, headers=headers, json={**decision, "decision": "reject"}
            ).status_code
            == 409
        )
        with open_db(path) as db:
            assert db.execute("SELECT count(*) FROM receipts").fetchone()[0] == 1
            assert db.execute("SELECT count(*) FROM decisions").fetchone()[0] == 2
            assert not db.execute("PRAGMA foreign_key_check").fetchall()
        audit = client.post(
            API + "/sessions", json={**credentials, "username": "reviewer"}
        )
        auditor = {**headers, "X-CSRF-Token": audit.json()["csrf_token"]}
        assert len(client.get(API + "/scenarios").json()) == 20
        assert client.get(runs).json()[0]["run_id"] == rid
        assert client.get(url + "/report").json()["outcome"] == "resolved"
        events = client.get(url + "/events").json()
        assert (
            client.get(url + "/events", params={"after": events[-2]["id"]}).json()
            == events[-1:]
        )
        assert client.get(runs + "/missing").status_code == 404
        assert client.post(runs, headers=auditor, json=body).status_code == 403
        assert client.post(endpoint, headers=auditor, json=decision).status_code == 403
        assert (
            client.delete(API + "/sessions/current", headers=auditor).status_code == 204
        )
        assert client.get(url).status_code == 401


def test_reconcile_before_intake_and_observe_live_job(tmp_path: Path) -> None:
    path = tmp_path / "app.db"
    with open_db(path) as db:
        rid = enqueue(db, load_scenario("SC-01"))
        with db:
            db.execute(
                """UPDATE resources SET state_json=json_set(state_json,'$.status','running'),version=version+1
                          WHERE run_id=? AND kind='job'""",
                (rid,),
            )
            db.execute("UPDATE workflow_requests SET finished=1 WHERE run_id=?", (rid,))
        executing = start(db, load_scenario("SC-01"))
        pid = str(report(db, executing)["proposal_id"])
        decide(db, executing, pid, "approve", "local", defer=True)
        expected = incident.execute_approved(db, executing, pid)
        assert expected
    with TestClient(create_app(path)), open_db(path) as db:
        assert report(db, rid)["status"] == "escalated"
        assert report(db, executing)["status"] == "resolved"
        assert incident.execute_approved(db, executing, pid) == expected


def test_readiness_checks_fallback(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    primary, fallback = "qwen2.5:3b", "qwen2.5:1.5b"
    monkeypatch.setenv("PRIMARY_MODEL", primary)
    monkeypatch.setenv("FALLBACK_MODEL", fallback)
    installed = [primary, "all-minilm:latest"]

    def tags(url: str, timeout: float) -> httpx.Response:
        return httpx.Response(
            200,
            request=httpx.Request("GET", url),
            json={"models": [{"name": name} for name in installed]},
        )

    monkeypatch.setattr(httpx, "get", tags)
    with TestClient(create_app(tmp_path / "app.db")) as client:
        assert client.get(API + "/health/ready").status_code == 503
        installed.append(fallback)
        assert client.get(API + "/health/ready").status_code == 200


def test_upgrade_populated_aggregate_database(tmp_path: Path) -> None:
    path = tmp_path / "legacy.db"
    with open_db(tmp_path / "source.db") as source:
        rid = start(source, load_scenario("SC-01"))
        row = source.execute("SELECT * FROM runs").fetchone()
        states = dict(source.execute("SELECT kind,state_json FROM resources"))
    legacy = sqlite3.connect(path)
    with legacy:
        legacy.executescript("""
            CREATE TABLE runs(id TEXT PRIMARY KEY,scenario_id TEXT,fixture_version TEXT,
            status TEXT CHECK(status IN ('awaiting_approval','resolved')), summary TEXT,proposal_id TEXT UNIQUE,proposal_json TEXT);
            CREATE TABLE resources(run_id TEXT PRIMARY KEY REFERENCES runs(id),job_json TEXT,settlement_json TEXT,file_json TEXT);
            CREATE TABLE events(id INTEGER PRIMARY KEY,run_id TEXT REFERENCES runs(id),event TEXT,data_json TEXT,at TEXT);
        """)
        legacy.execute(
            "INSERT INTO runs VALUES (?,?,?,?,?,?,?)",
            tuple(
                row[k]
                for k in (
                    "id",
                    "scenario_id",
                    "fixture_version",
                    "status",
                    "summary",
                    "proposal_id",
                    "proposal_json",
                )
            ),
        )
        legacy.execute(
            "INSERT INTO resources VALUES (?,?,?,?)",
            (rid, states["job"], states["settlement"], states["file"]),
        )
        legacy.execute(
            "INSERT INTO events VALUES (1,?,'awaiting_approval','{}','2026-01-01T00:00:00Z')",
            (rid,),
        )
    legacy.close()
    with open_db(path) as db:
        work(db)
        decide(db, rid, row["proposal_id"], "approve", "test")
    with open_db(path) as db:
        assert report(db, rid)["status"] == "resolved"
        assert db.execute("PRAGMA foreign_keys").fetchone()[0] == 1
        assert db.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
        assert db.execute("PRAGMA busy_timeout").fetchone()[0] > 0
        assert not db.execute("PRAGMA foreign_key_check").fetchall()
        assert (
            json.loads(db.execute("SELECT result_json FROM receipts").fetchone()[0])[
                "job"
            ]["status"]
            == "succeeded"
        )
        with pytest.raises(sqlite3.IntegrityError), db:
            db.execute("UPDATE events SET data_json='invalid'")


def test_read_only_verified_report_is_eligible_for_memory(tmp_path: Path) -> None:
    with open_db(tmp_path / "app.db") as db:
        verified = start(db, load_scenario("SC-12"))
        disputed = enqueue(db, load_scenario("SC-13"))
        with db:
            db.execute(
                """UPDATE controls SET reading_json=json_set(reading_json,'$.confirmed_trades',0)
                          WHERE run_id=?""",
                (disputed,),
            )
        work(db, disputed)
        assert report(db, disputed)["status"] == "escalated"
        assert [p.run_id for p in verified_reports(db, "next", "RB-04")] == [verified]
