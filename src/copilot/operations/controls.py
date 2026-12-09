"""Observed controls used by the Week 1 deterministic diagnosis."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field


class ControlRecord(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    evidence_id: str


class Dependency(ControlRecord):
    kind: Literal["dependency"]
    upstream_job: str
    closed: bool
    business_date: str
    required_date: str


class Checkpoint(ControlRecord):
    kind: Literal["checkpoint"]
    committed_rows: Annotated[int, Field(ge=0)]
    checkpoint_id: str


class Checksum(ControlRecord):
    kind: Literal["checksum"]
    manifest_sha256: Annotated[str, Field(pattern="^[0-9a-f]{64}$")]
    observed_sha256: Annotated[str, Field(pattern="^[0-9a-f]{64}$")]


class Ledger(ControlRecord):
    kind: Literal["ledger"]
    confirmed_trades: Annotated[int, Field(ge=0)]


class Standby(ControlRecord):
    kind: Literal["standby"]
    primary_online: bool
    standby_name: str
    standby_online: bool
    lag_rows: Annotated[int, Field(ge=0)]


class ControlTotal(ControlRecord):
    kind: Literal["control_total"]
    sender_count: Annotated[int, Field(ge=0)]
    received_count: Annotated[int, Field(ge=0)]


class Lock(ControlRecord):
    kind: Literal["lock"]
    active_writers: Annotated[int, Field(ge=0)]
    rollback_complete: bool


Control = Annotated[
    Dependency | Checkpoint | Checksum | Ledger | Standby | ControlTotal | Lock,
    Field(discriminator="kind"),
]
