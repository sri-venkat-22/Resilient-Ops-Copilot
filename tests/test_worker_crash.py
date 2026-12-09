from pathlib import Path

from evaluation.crash_recovery import exercise


def test_sc01_worker_killed_after_commit(tmp_path: Path) -> None:
    result = exercise(tmp_path)
    assert result["private_key_passed"]
