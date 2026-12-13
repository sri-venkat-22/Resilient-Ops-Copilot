from pathlib import Path
from unittest.mock import patch

import httpx
import pytest
from opentelemetry.proto.collector.trace.v1.trace_service_pb2 import (
    ExportTraceServiceRequest,
    ExportTraceServiceResponse,
)
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor

from copilot.trace_export import BufferedTraceExporter


def test_collector_outage_replays_original_span_after_restart(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    url = "http://localhost:6006"
    exporter = BufferedTraceExporter(url, tmp_path)
    provider = TracerProvider(shutdown_on_exit=False)
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    with patch.object(httpx.Client, "post", side_effect=httpx.ConnectError("offline")):
        tracer = provider.get_tracer("worker")
        with tracer.start_as_current_span("collect") as span:
            original = span.get_span_context()
    (pending,) = exporter.folder.glob("*.otlp")
    payload = pending.read_bytes()
    stored = ExportTraceServiceRequest.FromString(payload)
    saved = stored.resource_spans[0].scope_spans[0].spans[0]
    assert (
        saved.name == "collect"
        and int.from_bytes(saved.span_id, "big") == original.span_id
    )
    assert int.from_bytes(saved.trace_id, "big") == original.trace_id
    resumed = BufferedTraceExporter(url, tmp_path)
    monkeypatch.setenv("PHOENIX_API_KEY", "test-collector-key")
    ack = ExportTraceServiceResponse()
    ack.partial_success.rejected_spans = 1
    request = httpx.Request("POST", resumed.url)
    replies = [
        httpx.Response(200, content=b"invalid response", request=request),
        httpx.Response(200, content=ack.SerializeToString(), request=request),
        httpx.Response(200, content=b"", request=request),
    ]
    with patch.object(httpx.Client, "post", side_effect=replies) as post:
        assert not resumed.drain() and pending.exists()
        assert not resumed.drain() and pending.exists()
        assert resumed.drain() and not pending.exists()
        assert [call.kwargs["content"] for call in post.call_args_list] == [
            payload,
            payload,
            payload,
        ]
        assert resumed.drain() and post.call_count == 3
        assert all(
            call.kwargs["headers"]["Authorization"] == "Bearer test-collector-key"
            for call in post.call_args_list
        )
    provider.shutdown()
