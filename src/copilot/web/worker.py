"""Wake the single checkpoint worker after a durable enqueue or decision."""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from threading import Event, Thread

from fastapi import FastAPI

from ..db import open_db
from ..workflow import work


class Worker:
    def __init__(self, path: Path):
        self.path = path
        self.wake = Event()
        self.stopping = Event()
        self.thread = Thread(target=self._serve, name="incident-worker")

    def drain(self) -> None:
        with open_db(self.path) as db:
            work(db)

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
        self.drain()
        self.stopping.clear()
        self.thread = Thread(target=self._serve, name="incident-worker")
        self.thread.start()
        try:
            yield
        finally:
            self.stopping.set()
            self.wake.set()
            self.thread.join()
