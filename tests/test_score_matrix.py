import json
from pathlib import Path

import pytest

from evaluation.score_matrix import summarize

EVIDENCE = Path(__file__).resolve().parents[1] / "docs/evaluation"


def test_matrix_requires_unique_cases_and_connected_traces(tmp_path: Path) -> None:
    original = json.loads((EVIDENCE / "matrix-evidence.json").read_text())
    row = original["cases"][0]
    archive = tmp_path / "evidence.json"
    crash = EVIDENCE / "crash-suite.json"
    archive.write_text(json.dumps({"cases": [row, row]}))
    with pytest.raises(ValueError, match="Duplicate"):
        summarize(archive, crash)

    archive.write_text(json.dumps({"cases": [row]}))
    assert summarize(archive, crash)["complete_traces"] == 1
    row["trace"]["spans"][-1]["parent_id"] = "missing-parent"
    archive.write_text(json.dumps({"cases": [row]}))
    scores = summarize(archive, crash)
    assert scores["complete_traces"] == 0
    assert not scores["final"]
