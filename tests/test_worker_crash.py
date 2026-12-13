from pathlib import Path

import pytest

from evaluation.crash_recovery import exercise


def test_sc01_worker_killed_after_commit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("PRIMARY_MODEL", "unused-in-crash-test")
    monkeypatch.setenv("CHECKPOINT_DB_PATH", str(tmp_path / "service.db"))
    result = exercise(tmp_path)
    assert result["private_key_passed"]
    assert not (tmp_path / "service.db").exists()
