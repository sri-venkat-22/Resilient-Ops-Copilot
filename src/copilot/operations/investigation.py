"""Evidence collected by both the inspection walkthrough and a durable run."""

from collections.abc import Iterator

from .controls import Control
from .fixtures import (
    FileObservation,
    Job,
    LogEntry,
    Record,
    Runbook,
    Scenario,
    Settlement,
)
from .retries import FaultPolicy, ReadSession
from .tools import ReadTools


class Investigation(Record):
    job: Job
    logs: list[LogEntry]
    settlement: Settlement
    runbook: Runbook
    file_checks: list[FileObservation]

    control: Control | None = None

    def ids(self) -> list[str]:
        return [
            self.job.evidence_id,
            *(log.evidence_id for log in self.logs),
            *(f.evidence_id for f in self.file_checks),
            self.settlement.evidence_id,
            *([self.control.evidence_id] if self.control else []),
        ]

    def events(self, scenario: Scenario) -> Iterator[tuple[str, object]]:
        yield "alert", {"scenario_id": scenario.scenario_id, "at": scenario.alert_at}
        yield "get_job_status", self.job.model_dump()
        yield "read_logs", [entry.model_dump() for entry in self.logs]
        yield "get_settlement_summary", self.settlement.model_dump()
        yield "read_runbook", self.runbook.model_dump()
        for observation in self.file_checks:
            yield "check_file", observation.model_dump()
        if self.control is not None:
            yield "read_control", self.control.model_dump()


def investigate(
    scenario: Scenario,
    session: ReadSession | None = None,
    current_file: FileObservation | None = None,
) -> Investigation:
    read = (session or ReadSession(scenario.scenario_id, FaultPolicy())).read
    tools = ReadTools(scenario, current_file)
    job = read(tools.get_job_status, scenario.job.job_id)
    logs = read(tools.read_logs, job.job_id)
    batch = read(tools.get_settlement_summary, job.job_id)
    runbook = read(tools.read_runbook, scenario.runbook_id)
    checks = []
    for _ in range(2):
        observation = read(tools.check_file, scenario.file_name)
        checks.append(observation)
        if observation.present:
            break
    return Investigation(
        job=job,
        logs=logs,
        settlement=batch,
        runbook=runbook,
        file_checks=checks,
        control=read(tools.read_control, job.job_id),
    )
