"""Seeded transient faults at the boundary of synthetic investigation reads."""

import hashlib
import json
import time
from collections import Counter
from collections.abc import Callable
from typing import TypedDict, TypeVar

from pydantic import Field
from pydantic_core import to_jsonable_python

from ..telemetry import active_span, emit, option
from ..tracing import span
from .fixtures import Record
from .registry import TOOLS

T = TypeVar("T")
BACKOFF = (0.5, 1.0, 2.0, 2.0, 2.0)
DEFAULT_READ_ATTEMPTS = len(BACKOFF) + 1


class FaultPolicy(Record):
    seed: int = 0
    fault_rate: float = Field(default=0, ge=0, le=1, allow_inf_nan=False)
    healing: bool = True
    # Unset preserves the combined switch of existing runs and --no-healing.
    retry_reads: bool | None = None
    read_attempts: int = Field(
        default=DEFAULT_READ_ATTEMPTS, ge=1, le=DEFAULT_READ_ATTEMPTS
    )

    @property
    def read_limit(self) -> int:
        enabled = self.healing if self.retry_reads is None else self.retry_reads
        return self.read_attempts if enabled else 1

    @classmethod
    def from_saved(cls, raw: str) -> "FaultPolicy":
        policy = json.loads(raw)
        policy.setdefault("read_attempts", 3)
        return cls.model_validate(policy)


class ReadEvent(TypedDict):
    event: str
    data: object


class TemporaryFailure(Exception):
    """Transient unavailability of a simulated read."""


class ReadExhausted(Exception):
    """A required observation could not be obtained within the attempt budget."""


class ReadSession:
    def __init__(self, scenario_id: str, policy: FaultPolicy) -> None:
        self.scenario_id = scenario_id
        self.policy = policy
        self.calls: Counter[str] = Counter()
        self.events: list[ReadEvent] = []

    def read(self, tool: Callable[[str], T], argument: str) -> T:
        name = tool.__name__
        spec = TOOLS.get(name)
        if spec is None or spec.classification != "read":
            raise ValueError(f"Unregistered read {name!r} for {argument!r}")
        spec.input_schema.model_validate(
            {next(iter(spec.input_schema.model_fields)): argument}
        )
        self.calls[name] += 1
        call = self.calls[name]
        limit = self.policy.read_limit
        for attempt in range(1, limit + 1):
            key = json.dumps([self.policy.seed, self.scenario_id, name, call, attempt])
            sample = int.from_bytes(hashlib.sha256(key.encode()).digest()[:8], "big")
            detail = {"tool": name, "call": call, "attempt": attempt}
            started = time.monotonic()
            tool_span = None
            try:
                with span(name, "TOOL", attempt=attempt, call=call):
                    tool_span = active_span()
                    emit("tool_started", **detail, argument=argument)
                    started = time.monotonic()
                    if (
                        option("fault") in ("timeout", "temporary")
                        and name == "get_job_status"
                        and attempt == 1
                    ):
                        if option("fault") == "temporary":
                            raise TemporaryFailure("Temporary tool unavailable")
                        raise TimeoutError("Injected tool timeout")
                    if sample < self.policy.fault_rate * (1 << 64):
                        raise TimeoutError("injected tool timeout")
                    started = time.monotonic()
                    value = tool(argument)
                    if time.monotonic() - started > spec.timeout_seconds:
                        raise TimeoutError(f"{name} exceeded its timeout")
                    spec.output_schema.model_validate(value)
            except (TimeoutError, TemporaryFailure) as exc:
                outcome = "timeout" if isinstance(exc, TimeoutError) else "temporary"
                delay = BACKOFF[attempt - 1] if attempt < limit else 0.0
                self.events.append(
                    {
                        "event": "tool_attempt",
                        "data": {
                            **detail,
                            "outcome": outcome,
                            "error": str(exc),
                            "retry_delay_s": delay,
                        },
                    }
                )
                emit(
                    "tool_completed",
                    span_id=tool_span,
                    **detail,
                    argument=argument,
                    outcome=outcome,
                    error=str(exc),
                    retry_delay_s=delay,
                    duration_ms=(time.monotonic() - started) * 1000,
                )
                if attempt == limit:
                    raise ReadExhausted(
                        f"{name} call {call} exhausted its {limit}-attempt budget ({exc})."
                    ) from exc
                time.sleep(delay)
            else:
                emit(
                    "tool_completed",
                    span_id=tool_span,
                    **detail,
                    argument=argument,
                    outcome="ok",
                    output=to_jsonable_python(value),
                    duration_ms=(time.monotonic() - started) * 1000,
                )
                self.events.append(
                    {"event": "tool_attempt", "data": {**detail, "outcome": "ok"}}
                )
                if value is not None:
                    self.events.append(
                        {"event": name, "data": to_jsonable_python(value)}
                    )
                return value
        raise AssertionError("unreachable attempt limit")
