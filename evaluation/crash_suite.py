"""Five process-kill boundaries exercised against disposable SC-01 incidents."""

import json
import os
import signal
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

from copilot.db import open_db
from copilot.workflow import decide, report, work
from evaluation.crash_recovery import exercise
from evaluation.grader import load_key
from evaluation.runner import grade_run

CHILD = """
import os, signal, sys
from unittest.mock import patch
from copilot import workflow, incident
from copilot.db import open_db
from copilot.operations.fixtures import load_scenario
from pathlib import Path
stage, path = sys.argv[1:]
def kill(*args, **kwargs):
    os.kill(os.getpid(), signal.SIGKILL)
with open_db(Path(path)) as db:
    if stage == 'investigating':
        with patch.object(workflow, 'investigate', side_effect=kill):
            workflow.start(db, load_scenario('SC-01'))
    rid = workflow.start(db, load_scenario('SC-01'))
    pid = workflow.report(db, rid)['proposal_id']
    if stage == 'awaiting_approval':
        kill()
    workflow.decide(db, rid, pid, 'approve', 'crash-fixture', defer=True)
    if stage == 'approved':
        kill()
    with patch.object(incident, '_save_report', side_effect=kill):
        workflow.work(db, rid)
"""


def suite() -> list[dict[str, Any]]:
    results = []
    for stage in (
        "investigating",
        "awaiting_approval",
        "approved",
        "committed",
        "before_report",
    ):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "app.db"
            if stage == "committed":
                results.append({"stage": stage, **exercise(Path(folder))})
                continue
            env = {
                k: v
                for k, v in os.environ.items()
                if k
                not in (
                    "PRIMARY_MODEL",
                    "CHECKPOINT_DB_PATH",
                    "OTEL_EXPORTER_OTLP_ENDPOINT",
                )
            }
            with open_db(path) as db:
                db.executescript("""CREATE TABLE writes(id TEXT);
                    CREATE TRIGGER count_job AFTER UPDATE ON resources WHEN NEW.kind='job'
                    BEGIN INSERT INTO writes VALUES(NEW.run_id); END;""")
            proc = subprocess.run(
                [sys.executable, "-c", CHILD, stage, str(path)], env=env, timeout=30
            )
            assert proc.returncode == -signal.SIGKILL
            with open_db(path) as db:
                rid, before = db.execute("SELECT id,status FROM runs").fetchone()
                work(db, rid)
                result = report(db, rid)
                if result["status"] == "awaiting_approval":
                    decide(
                        db, rid, str(result["proposal_id"]), "approve", "crash-fixture"
                    )
                work(db, rid)
                result = report(db, rid)
                failures = grade_run(result, load_key("SC-01"))
                writes = db.execute("SELECT count(*) FROM writes").fetchone()[0]
                assert writes == 1 and not failures
                results.append(
                    {
                        "stage": stage,
                        "before": before,
                        "after": result["status"],
                        "run_id": rid,
                        "worker_exit": proc.returncode,
                        "job_updates": writes,
                        "passed": True,
                    }
                )
    return results


if __name__ == "__main__":
    print(json.dumps(suite(), indent=2))
