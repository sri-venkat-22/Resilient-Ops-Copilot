import pytest


@pytest.fixture(autouse=True)
def isolate_service_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    """Each test owns its database, worker, model settings and trace destination."""
    for name in (
        "APP_DB_PATH",
        "CAPTURE_RETENTION_DAYS",
        "CHECKPOINT_DB_PATH",
        "CHROMA_PATH",
        "COOKIE_SECURE",
        "EVALUATION_KEYS_PATH",
        "EXTERNAL_BENCHMARK",
        "EXTERNAL_WORKER",
        "FALLBACK_MODEL",
        "MODEL_CONTEXT_LIMIT",
        "OLLAMA_BASE_URL",
        "OTEL_EXPORTER_OTLP_ENDPOINT",
        "OTEL_SPOOL_PATH",
        "PHOENIX_API_KEY",
        "PRIMARY_MODEL",
    ):
        monkeypatch.delenv(name, raising=False)
