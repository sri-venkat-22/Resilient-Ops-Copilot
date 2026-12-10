"""Load and pin the instructions used for a diagnosis."""

from hashlib import sha256
from importlib.resources import files
from typing import Literal

import yaml  # type: ignore[import-untyped]
from pydantic import Field

from .operations.fixtures import Record

PromptVersion = Literal["v1", "v2"]


class Prompt(Record):
    version: PromptVersion
    system: str = Field(min_length=1)
    repair: str | None = Field(default=None, min_length=1)

    ledger_reconciliation: str | None = None

    @property
    def digest(self) -> str:
        return sha256(self.system.encode()).hexdigest()


def load_prompt(version: PromptVersion, runbook_id: str | None = None) -> Prompt:
    if version not in ("v1", "v2"):
        raise ValueError(f"Unknown prompt version {version!r}")
    source = files("copilot").joinpath("prompts", f"{version}.yaml")
    prompt = Prompt.model_validate(yaml.safe_load(source.read_text(encoding="utf-8")))
    if prompt.version != version:
        raise ValueError("Prompt version differs from its filename")
    if runbook_id == "RB-04" and prompt.ledger_reconciliation:
        return prompt.model_copy(
            update={"system": prompt.system + "\n" + prompt.ledger_reconciliation}
        )
    return prompt
