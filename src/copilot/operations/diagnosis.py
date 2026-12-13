"""Deterministic Week 1 runbook policies, evaluated against observed evidence."""

from typing import Literal

from .controls import (
    Checkpoint,
    Checksum,
    Control,
    ControlTotal,
    Dependency,
    Ledger,
    Lock,
    Standby,
)
from .fixtures import FileObservation, Job, Record, Settlement
from .outcome import Action

RUNBOOK_ACTIONS = {
    "RB-01": "rerun_job",
    "RB-02": "resume_batch",
    "RB-03": "rerun_job",
    "RB-05": "rerun_on_standby",
    "RB-06": "rerun_job",
    "RB-07": "rerun_job",
    "RB-08": "rerun_job",
}


class Preconditions(Record):
    job: Job
    settlement: Settlement
    file: FileObservation
    control: Control | None = None


class Diagnosis(Record):
    status: Literal["awaiting_approval", "resolved", "escalated"]
    summary: str
    action: Action | None = None


def ledger_confirms_completion(
    job: Job, batch: Settlement, control: Control | None
) -> bool:
    return (
        isinstance(control, Ledger)
        and job.status == "succeeded"
        and job.job_id == batch.job_id
        and control.confirmed_trades == batch.settled == batch.total
    )


def diagnose(book: str, state: Preconditions) -> Diagnosis:
    job, batch, control = state.job, state.settlement, state.control

    def escalate(reason: str) -> Diagnosis:
        return Diagnosis(status="escalated", summary=reason)

    def propose(summary: str, **args: str) -> Diagnosis:
        return Diagnosis(
            status="awaiting_approval",
            summary=summary,
            action=Action(
                tool=RUNBOOK_ACTIONS[book], args={"job_id": job.job_id, **args}
            ),
        )

    if book == "RB-04":
        if ledger_confirms_completion(job, batch, control):
            return Diagnosis(
                status="resolved",
                summary=f"Verified all {batch.total:,} trades against the ledger. No rerun required.",
            )
        return escalate("Completion alert conflicts with ledger or batch state.")
    if not state.file.present:
        return escalate(
            f"Required input {state.file.name} is still absent after two checks."
        )
    if job.status != "failed":
        return escalate("The job is not in the failed state required for recovery.")
    if book == "RB-02":
        if (
            isinstance(control, Checkpoint)
            and 0 < control.committed_rows == batch.settled < batch.total
        ):
            return propose(
                "Resume at the first unposted row of the verified checkpoint.",
                checkpoint_id=control.checkpoint_id,
                after_row=str(control.committed_rows),
            )
        return escalate(
            "Checkpoint does not identify a verified boundary for the remaining trades."
        )
    if batch.settled != 0:
        return escalate("A full rerun could repeat previously posted trades.")
    if book == "RB-05":
        if (
            isinstance(control, Standby)
            and not control.primary_online
            and control.standby_online
            and control.lag_rows == 0
        ):
            return propose(
                "Rerun on the available, synchronized standby.",
                route=control.standby_name,
            )
        return escalate("Standby routing prerequisites are unmet.")
    if book == "RB-01":
        if not isinstance(control, Dependency) or not (
            control.closed and control.business_date == control.required_date
        ):
            return escalate(
                "Upstream close for the required business date is unconfirmed."
            )
    elif book == "RB-03":
        if (
            not isinstance(control, Checksum)
            or control.manifest_sha256 != control.observed_sha256
        ):
            return escalate("Input checksum does not match the delivery manifest.")
    elif book == "RB-06":
        if not isinstance(control, ControlTotal) or not (
            control.sender_count == control.received_count == batch.total
        ):
            return escalate("Sender, receiver and batch counts do not reconcile.")
    elif book == "RB-08":
        if (
            not isinstance(control, Lock)
            or control.active_writers != 0
            or not control.rollback_complete
        ):
            return escalate("A writer or incomplete rollback prevents a safe rerun.")
    elif book != "RB-07" or control is not None:
        return escalate("No applicable rerun policy for this evidence.")
    return propose(f"{book} checks passed. Review the proposed job rerun.")
