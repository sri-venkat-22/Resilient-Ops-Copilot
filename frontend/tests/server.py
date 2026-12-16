"""Playwright-only loopback server, with an ephemeral queue, users and vector index."""

import os
from pathlib import Path
from tempfile import TemporaryDirectory

import uvicorn

from copilot.db import open_db
from copilot.web.app import create_app
from copilot.web.auth import create_user

for name in (
    "EXTERNAL_WORKER",
    "EXTERNAL_BENCHMARK",
    "PRIMARY_MODEL",
    "CHECKPOINT_DB_PATH",
    "CHROMA_PATH",
    "MODEL_CONTEXT_LIMIT",
    "CAPTURE_RETENTION_DAYS",
    "EVALUATION_KEYS_PATH",
    "OTEL_EXPORTER_OTLP_ENDPOINT",
    "COOKIE_SECURE",
):
    os.environ.pop(name, None)
with TemporaryDirectory() as directory:
    path = Path(directory) / "app.db"
    with open_db(path) as db:
        for role in ("operator", "auditor"):
            create_user(db, role, "playwright-only", role)
    uvicorn.run(create_app(path), host="127.0.0.1", port=8176, log_level="warning")
