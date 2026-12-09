"""Each instance owns the observation clock for one synthetic incident."""

from .controls import Control
from .fixtures import (
    FileObservation,
    Job,
    LogEntry,
    Runbook,
    Scenario,
    Settlement,
    public_record,
)


class ReadTools:
    def __init__(
        self, scenario: Scenario, current_file: FileObservation | None = None
    ) -> None:
        self._scenario = scenario
        self._current_file = current_file
        self._file_checks = 0

    def get_job_status(self, job_id: str) -> Job:
        if job_id != self._scenario.job.job_id:
            raise ValueError(f"Unknown job {job_id!r}")
        return self._scenario.job

    def read_logs(self, job_id: str) -> list[LogEntry]:
        self.get_job_status(job_id)
        return list(self._scenario.logs)

    def check_file(self, name: str) -> FileObservation:
        if name != self._scenario.file_name:
            raise ValueError(f"Unknown input file {name!r}")
        if self._current_file is not None:
            return self._current_file
        self._file_checks += 1
        arrives = self._scenario.file_arrives_on_check
        return FileObservation(
            evidence_id=f"file-{self._file_checks:02}",
            name=name,
            present=arrives is not None and self._file_checks >= arrives,
        )

    def read_runbook(self, runbook_id: str) -> Runbook:
        if runbook_id != self._scenario.runbook_id:
            raise ValueError(f"Unknown runbook {runbook_id!r}")
        book = Runbook.model_validate_json(public_record("runbooks", runbook_id))
        if book.runbook_id != runbook_id:
            raise ValueError("Runbook ID differs from catalog filename")
        return book

    def read_control(self, job_id: str) -> Control | None:
        self.get_job_status(job_id)
        return self._scenario.control

    def get_settlement_summary(self, job_id: str) -> Settlement:
        self.get_job_status(job_id)
        return self._scenario.settlement
