"""Retain original OTLP batches until the local collector acknowledges them."""

import fcntl
import hashlib
import logging
import os
from collections.abc import Sequence
from pathlib import Path
from uuid import uuid4

import httpx
from google.protobuf.message import DecodeError  # type: ignore[import-untyped]
from opentelemetry.exporter.otlp.proto.common.trace_encoder import encode_spans
from opentelemetry.proto.collector.trace.v1.trace_service_pb2 import (
    ExportTraceServiceResponse,
)
from opentelemetry.sdk.trace import ReadableSpan
from opentelemetry.sdk.trace.export import SpanExporter, SpanExportResult

log = logging.getLogger(__name__)


def phoenix_headers() -> dict[str, str]:
    key = os.getenv("PHOENIX_API_KEY")
    return {"Authorization": f"Bearer {key}"} if key else {}


class BufferedTraceExporter(SpanExporter):
    def __init__(self, endpoint: str, root: Path) -> None:
        self.url = endpoint.rstrip("/") + "/v1/traces"
        self.folder = root / hashlib.sha256(self.url.encode()).hexdigest()[:16]
        self.folder.mkdir(parents=True, exist_ok=True)

    def export(self, spans: Sequence[ReadableSpan]) -> SpanExportResult:
        payload = encode_spans(spans).SerializeToString()
        pending = self.folder / (uuid4().hex + ".tmp")
        with pending.open("xb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        pending.replace(pending.with_suffix(".otlp"))
        return SpanExportResult.SUCCESS if self.drain() else SpanExportResult.FAILURE

    def drain(self) -> bool:
        # Web and worker may share a volume. Keep original IDs on every retry.
        with (self.folder / ".lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            with httpx.Client(timeout=10) as client:
                for path in sorted(self.folder.glob("*.otlp")):
                    try:
                        response = client.post(
                            self.url,
                            content=path.read_bytes(),
                            headers={
                                "Content-Type": "application/x-protobuf",
                                **phoenix_headers(),
                            },
                        )
                        response.raise_for_status()
                        ack = ExportTraceServiceResponse.FromString(response.content)
                        if ack.partial_success.rejected_spans:
                            log.error("Phoenix rejected spans in %s", path.name)
                            return False
                    except (httpx.HTTPError, DecodeError) as exc:
                        log.warning(
                            "Keeping OTLP batch for retry: %s", type(exc).__name__
                        )
                        return False
                    path.unlink()
        return True
