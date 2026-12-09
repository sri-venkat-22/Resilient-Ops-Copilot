"""Public export format shared by the runtime and the offline grader."""

from .fixtures import Job, Record, Settlement


class Action(Record):
    tool: str
    args: dict[str, str]


class Receipt(Record):
    proposal_id: str
    action: Action


class ObservedOutcome(Record):
    scenario_id: str
    fixture_version: str
    job: Job
    settlement: Settlement
    receipts: list[Receipt]
