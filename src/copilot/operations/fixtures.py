"""Typed, public inputs for the synthetic incident world."""

import re
from importlib.resources import files
from importlib.resources.abc import Traversable
from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from .controls import Control


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)


class Job(Record):
    evidence_id: str
    job_id: str
    status: Literal["failed", "running", "succeeded"]
    execution_route: str | None = None
    resumed_after: int | None = None


class LogEntry(Record):
    evidence_id: str
    at: str
    message: Annotated[str, Field(max_length=2048)]


class Settlement(Record):
    evidence_id: str
    job_id: str
    total: Annotated[int, Field(ge=0)]
    settled: Annotated[int, Field(ge=0)]

    @model_validator(mode="after")
    def check_counts(self) -> "Settlement":
        if self.settled > self.total:
            raise ValueError("settled trades exceed batch total")
        return self


class FileObservation(Record):
    evidence_id: str
    name: str
    present: bool


class Runbook(Record):
    runbook_id: str
    title: str
    steps: list[str]


class Scenario(Record):
    scenario_id: str
    fixture_version: str
    alert_at: str
    job: Job
    logs: Annotated[list[LogEntry], Field(max_length=100)]
    file_name: str
    file_arrives_on_check: Annotated[int, Field(ge=1)] | None
    settlement: Settlement
    runbook_id: str

    control: Control | None = None

    @model_validator(mode="after")
    def check_batch_job(self) -> "Scenario":
        if self.job.job_id != self.settlement.job_id:
            raise ValueError("batch and job IDs differ")
        return self


def _public_root() -> Traversable:
    # Hatch bundles public data in wheels. In an editable checkout it lives
    # alongside src/ so changes to a fixture take effect immediately.
    root = files("copilot").joinpath("data")
    if not root.is_dir():
        root = Path(__file__).resolve().parents[3] / "data"
    return root


def memory_seed() -> str:
    return _public_root().joinpath("memory_seed", "v1.json").read_text(encoding="utf-8")


def scenario_ids() -> list[str]:
    return sorted(
        entry.name[:-5]
        for entry in _public_root().joinpath("scenarios").iterdir()
        if entry.is_file() and re.fullmatch(r"SC-[0-9]{2}\.json", entry.name)
    )


def public_record(folder: str, record_id: str) -> str:
    prefix = {"scenarios": "SC", "runbooks": "RB"}.get(folder)
    if not prefix or not re.fullmatch(prefix + r"-[0-9]{2}", record_id):
        raise ValueError(f"Invalid catalog reference {record_id!r}")
    path = _public_root().joinpath(folder).joinpath(record_id + ".json")
    if not path.is_file():
        raise ValueError(f"Unknown {folder} entry {record_id!r}")
    return path.read_text(encoding="utf-8")


def load_scenario(scenario_id: str) -> Scenario:
    scenario = Scenario.model_validate_json(public_record("scenarios", scenario_id))
    if scenario.scenario_id != scenario_id:
        raise ValueError("Scenario ID differs from catalog filename")
    return scenario
