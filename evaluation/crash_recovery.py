"""Reproduce the SC-01 post-commit SIGKILL in a disposable pair of SQLite databases."""

import json
import signal
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

from langgraph.checkpoint.sqlite import SqliteSaver

from copilot.db import open_db
from copilot.workflow import build_graph
from evaluation.grader import load_key
from evaluation.runner import deterministic_env, grade_run

# The child uses the production CLI and executor. Terminate as soon as the real
# transaction returns, while the execute node still owes LangGraph its result.
KILL_WORKER = """
import os
import signal
from unittest.mock import patch
from copilot import cli, incident

execute = incident.execute_approved
def kill_after_commit(*args):
    committed = execute(*args)
    if committed:
        os.kill(os.getpid(), signal.SIGKILL)
    return committed

with patch.object(incident, "execute_approved", kill_after_commit):
    cli.main()
"""


def exercise(folder: Path) -> dict[str, Any]:
    app = folder / "app.db"
    checkpoints = folder / "checkpoints.db"
    env = {**deterministic_env(), "CHECKPOINT_DB_PATH": str(checkpoints)}

    def cli(*args: str) -> dict[str, Any]:
        output = subprocess.check_output(
            [sys.executable, "-m", "copilot.cli", "--db", str(app), *args],
            env=env,
            timeout=30,
        )
        result: dict[str, Any] = json.loads(output)
        return result

    run = cli("run", "SC-01")
    rid, pid = run["run_id"], run["proposal_id"]

    def observe() -> dict[str, Any]:
        with (
            open_db(app) as db,
            SqliteSaver.from_conn_string(str(checkpoints)) as saver,
        ):
            state = build_graph(db, saver).get_state(
                {"configurable": {"thread_id": rid}}
            )
            report = cli("show", rid)
            snapshot = report["snapshot"]
            return {
                "checkpoint_id": state.config["configurable"]["checkpoint_id"],
                "next_nodes": list(state.next),
                "status": report["status"],
                "approvals": db.execute(
                    "SELECT COUNT(*) FROM decisions WHERE proposal_id=? AND choice='approve'",
                    (pid,),
                ).fetchone()[0],
                "resource_writes": db.execute(
                    "SELECT COUNT(*) FROM counted_writes WHERE run_id=?", (rid,)
                ).fetchone()[0],
                "rerun_events": sum(
                    e["event"] == "rerun_job" for e in report["events"]
                ),
                "receipts": len(snapshot["receipts"]),
                "settled": snapshot["settlement"]["settled"],
                "total": snapshot["settlement"]["total"],
            }

    with open_db(app) as db:
        db.executescript("""
            CREATE TABLE counted_writes(run_id TEXT);
            CREATE TRIGGER count_resource_updates AFTER UPDATE ON resources WHEN NEW.kind='job'
            BEGIN INSERT INTO counted_writes VALUES (NEW.run_id); END;
        """)
    cli("worker", rid)
    waiting = observe()
    assert waiting["next_nodes"] == ["approval"] and waiting["resource_writes"] == 0
    saved = cli("decide", rid, "approve", "--proposal", pid, "--defer")
    assert saved["status"] == "approved" and not saved["snapshot"]["receipts"]

    killed = subprocess.run(
        [sys.executable, "-c", KILL_WORKER, "--db", str(app), "worker", rid],
        env=env,
        timeout=30,
        check=False,
    )
    assert killed.returncode == -signal.SIGKILL, killed.returncode
    before = observe()
    assert before["next_nodes"] == ["execute"] and before["status"] == "verifying", (
        before
    )

    cli("worker")  # New process discovers unfinished work in the durable queue.
    after = observe()
    assert after["next_nodes"] == [] and after["status"] == "resolved", after
    assert before["checkpoint_id"] != after["checkpoint_id"]
    for sample in (before, after):
        assert (
            sample["approvals"]
            == sample["resource_writes"]
            == sample["rerun_events"]
            == sample["receipts"]
            == 1
        ), sample
        assert sample["settled"] == sample["total"] == 1240, sample
    final = cli("show", rid)
    assert [e["event"] for e in final["events"]][-4:] == [
        "decision",
        "rerun_job",
        "verify",
        "resolved",
    ]
    failures = grade_run(final, load_key("SC-01"))
    assert not failures, failures
    assert cli("worker", rid) == final
    assert observe() == after
    return {
        "scenario_id": "SC-01",
        "thread_id": rid,
        "proposal_id": pid,
        "worker_exit": killed.returncode,
        "signal": "SIGKILL",
        "approval": "test fixture",
        "after_kill": before,
        "after_restart": after,
        "private_key_passed": True,
    }


def main() -> None:
    with TemporaryDirectory() as folder:
        print(json.dumps(exercise(Path(folder)), indent=2))


if __name__ == "__main__":
    main()
