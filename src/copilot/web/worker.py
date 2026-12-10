"""Wake the single checkpoint worker after a durable enqueue or decision."""

import fcntl
import logging
import os
import subprocess
import sys
import time
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager, suppress
from pathlib import Path
from threading import Event, Thread

from fastapi import FastAPI
from langgraph.checkpoint.sqlite import SqliteSaver

from ..db import open_db
from ..incident import expire_investigation
from ..workflow import checkpoint_path, reconcile_requests


class Worker:
    def __init__(self, path: Path):
        self.path = path
        self.external = os.getenv("EXTERNAL_WORKER") == "1"
        self.wake = Event()
        self.stopping = Event()
        self.thread = Thread(target=self._serve, name="incident-worker")

    def available(self) -> bool:
        if not self.external:
            return self.thread.is_alive()
        with self.path.with_suffix(".worker.lock").open("a") as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                return self.heartbeat_age() <= 60
        return False

    def heartbeat_age(self) -> float:
        try:
            return max(
                0.0, time.time() - self.path.with_suffix(".heartbeat").stat().st_mtime
            )
        except FileNotFoundError:
            return float("inf")

    def initialize(self) -> None:
        with open_db(self.path) as db:
            reconcile_requests(db)
            path = checkpoint_path(db)
            path.parent.mkdir(parents=True, exist_ok=True)
            with SqliteSaver.from_conn_string(str(path)) as saver:
                saver.setup()

    def drain(self) -> None:
        heartbeat = self.path.with_suffix(".heartbeat")
        heartbeat.touch()
        with open_db(self.path) as db:
            rows = db.execute("""SELECT q.run_id FROM workflow_requests q LEFT JOIN runs r ON r.id=q.run_id
                LEFT JOIN decisions d ON d.proposal_id=r.proposal_id WHERE q.finished=0
                AND (r.status IS NULL OR r.status!='awaiting_approval' OR d.choice IS NOT NULL)
                ORDER BY coalesce(r.status='queued',1),q.rowid""").fetchall()
            for (rid,) in rows:
                if self.stopping.is_set():
                    break
                deadline = time.monotonic() + 360
                with subprocess.Popen(
                    [
                        sys.executable,
                        "-m",
                        "copilot.cli",
                        "--db",
                        str(self.path),
                        "worker",
                        rid,
                    ],
                    stdout=subprocess.DEVNULL,
                ) as process:
                    while process.poll() is None:
                        heartbeat.touch()
                        if time.monotonic() >= deadline:
                            process.kill()
                            process.wait()
                            expire_investigation(db, rid)
                            logging.getLogger(__name__).error(
                                "Worker deadline exceeded for run %s", rid
                            )
                            break
                        with suppress(subprocess.TimeoutExpired):
                            process.wait(timeout=2)
                    if process.returncode:
                        logging.getLogger(__name__).error(
                            "Worker exited with code %s for run %s",
                            process.returncode,
                            rid,
                        )

    def _serve(self) -> None:
        while not self.stopping.is_set():
            self.wake.wait(5)
            self.wake.clear()
            if not self.stopping.is_set():
                try:
                    self.drain()
                except Exception:
                    logging.getLogger(__name__).exception(
                        "Could not advance the incident queue"
                    )

    @asynccontextmanager
    async def lifespan(self, app: FastAPI) -> AsyncIterator[None]:
        if self.external:
            with open_db(self.path):
                pass
            yield
            return
        self.initialize()
        self.stopping.clear()
        self.drain()
        self.thread = Thread(target=self._serve, name="incident-worker")
        self.thread.start()
        try:
            yield
        finally:
            self.stopping.set()
            self.wake.set()
            self.thread.join()
