"""Schemas for the local worker's observation and settlement tools."""

from dataclasses import dataclass
from typing import Annotated, Any, Literal

from pydantic import Field, RootModel

from .controls import Control
from .fixtures import FileObservation, Job, LogEntry, Record, Runbook, Settlement


class JobInput(Record):
    job_id: str = Field(min_length=1)


class FileInput(Record):
    name: str = Field(min_length=1)


class RunbookInput(Record):
    runbook_id: str = Field(min_length=1)


class ResumeInput(JobInput):
    checkpoint_id: str = Field(min_length=1)
    after_row: str = Field(pattern=r"^[1-9][0-9]*$")


class StandbyInput(JobInput):
    route: str = Field(min_length=1)


class WriteResult(Record):
    job: Job
    settlement: Settlement


@dataclass(frozen=True)
class Tool:
    name: str
    classification: Literal["read", "write"]
    input_schema: type[Record]
    output_schema: type[Record] | type[RootModel[Any]]
    timeout_seconds: float


TOOLS = {
    tool.name: tool
    for tool in (
        Tool("get_job_status", "read", JobInput, Job, 5),
        Tool(
            "read_logs",
            "read",
            JobInput,
            RootModel[Annotated[list[LogEntry], Field(max_length=100)]],
            5,
        ),
        Tool("check_file", "read", FileInput, FileObservation, 5),
        Tool("read_runbook", "read", RunbookInput, Runbook, 5),
        Tool("read_control", "read", JobInput, RootModel[Control | None], 5),
        Tool("get_settlement_summary", "read", JobInput, Settlement, 5),
        Tool("rerun_job", "write", JobInput, WriteResult, 10),
        Tool("resume_batch", "write", ResumeInput, WriteResult, 10),
        Tool("rerun_on_standby", "write", StandbyInput, WriteResult, 10),
    )
}


def validate_action(name: str, args: dict[str, str]) -> Tool:
    spec = TOOLS.get(name)
    if not spec or spec.classification != "write":
        raise ValueError("Unknown recovery action.")
    spec.input_schema.model_validate(args)
    return spec
