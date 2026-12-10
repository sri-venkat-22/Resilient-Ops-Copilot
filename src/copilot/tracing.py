"""Local OTLP spans linked by the durable run ID across worker restarts."""

import hashlib
import os
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from functools import cache, wraps
from pathlib import Path
from typing import ParamSpec, TypeVar

from opentelemetry import trace
from opentelemetry.context import Context
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.sdk.trace.id_generator import RandomIdGenerator

from .trace_export import BufferedTraceExporter

P = ParamSpec("P")
T = TypeVar("T")


def trace_id(run_id: str) -> str:
    return hashlib.sha256(run_id.encode()).hexdigest()[:32]


_root_id: ContextVar[str] = ContextVar("incident_root", default="")


class IncidentIds(RandomIdGenerator):
    def generate_trace_id(self) -> int:
        rid = _root_id.get()
        return int(trace_id(rid), 16) if rid else super().generate_trace_id()

    def generate_span_id(self) -> int:
        rid = _root_id.get()
        return int(trace_id(rid)[-16:], 16) if rid else super().generate_span_id()


def created(rid: str, case: str) -> None:
    endpoint = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT")
    if endpoint:
        token = _root_id.set(rid)
        try:
            provider(endpoint).get_tracer("copilot").start_span(
                "incident.created",
                context=Context(),
                attributes={
                    "openinference.span.kind": "CHAIN",
                    "run.id": rid,
                    "scenario.id": case,
                },
            ).end()
        finally:
            _root_id.reset(token)


@cache
def exporter(endpoint: str) -> BufferedTraceExporter:
    default = (
        Path(os.getenv("APP_DB_PATH", "~/.local/share/resilient-ops-copilot/app.db"))
        .expanduser()
        .parent
        / "otlp-pending"
    )
    return BufferedTraceExporter(
        endpoint, Path(os.getenv("OTEL_SPOOL_PATH", str(default)))
    )


def flush_traces(endpoint: str) -> None:
    if not provider(endpoint).force_flush() or not exporter(endpoint).drain():
        raise RuntimeError(
            "Phoenix has unacknowledged trace batches. Restore the collector and retry."
        )


@cache
def provider(endpoint: str) -> TracerProvider:
    result = TracerProvider(
        id_generator=IncidentIds(),
        resource=Resource.create(
            {
                "service.name": "settlement-copilot",
                "openinference.project.name": "settlement-copilot",
            }
        ),
    )
    result.add_span_processor(BatchSpanProcessor(exporter(endpoint)))
    return result


@contextmanager
def span(
    name: str, kind: str, run_id: str | None = None, **attributes: str | int
) -> Iterator[None]:
    endpoint = os.environ.get("OTEL_EXPORTER_OTLP_ENDPOINT")
    if not endpoint:
        yield
        return
    context: Context | None = None
    if run_id:
        identity = trace.SpanContext(
            int(trace_id(run_id), 16),
            int(trace_id(run_id)[-16:], 16),
            True,
            trace.TraceFlags(trace.TraceFlags.SAMPLED),
        )
        context = trace.set_span_in_context(trace.NonRecordingSpan(identity))
        attributes["run.id"] = run_id
    attributes["openinference.span.kind"] = kind
    with (
        provider(endpoint)
        .get_tracer("copilot")
        .start_as_current_span(
            name, context=context, attributes=attributes, record_exception=False
        )
    ):
        yield


def node(fn: Callable[P, T]) -> Callable[P, T]:
    @wraps(fn)
    def wrapped(*args: P.args, **kwargs: P.kwargs) -> T:
        state = args[0]
        assert isinstance(state, dict)
        with span(fn.__name__, "CHAIN", state["run_id"]):
            return fn(*args, **kwargs)

    return wrapped
