"""Archive measured case evidence and recompute scores without the worker or model."""

import argparse
import json
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any

import httpx

from copilot.operations.fixtures import scenario_ids
from copilot.trace_export import phoenix_headers
from copilot.tracing import trace_id
from evaluation.matrix import BATCHES, save


def archive(folder: Path, output: Path, endpoint: str) -> None:
    traces = {}
    params: dict[str, str] = {"include_spans": "true", "limit": "100"}
    while True:
        response = httpx.get(
            endpoint.rstrip("/") + "/v1/projects/settlement-copilot/traces",
            params=params,
            headers=phoenix_headers(),
            timeout=45,
        )
        response.raise_for_status()
        page = response.json()
        traces.update({t["trace_id"]: t for t in page["data"]})
        if not page["next_cursor"]:
            break
        params["cursor"] = page["next_cursor"]
    rows = []
    directories = {
        p.parent
        for name in ("run.json", "review.json")
        for p in folder.glob("*/*/" + name)
    }
    for directory in sorted(directories):
        snapshots = [
            json.loads(path.read_text())
            for path in (directory / "review.json", directory / "run.json")
            if path.exists()
        ]
        row = max(
            snapshots,
            key=lambda snapshot: (
                snapshot["updated_at"],
                snapshot["failures"] is not None,
            ),
        )
        row["trace"] = traces.get(row["trace_id"])
        rows.append(row)
    save(
        output,
        {"manifest": json.loads((folder / "manifest.json").read_text()), "cases": rows},
    )


def connected_trace(trace: dict[str, Any], run_id: str) -> bool:
    if trace.get("trace_id") != trace_id(run_id):
        return False
    spans = trace.get("spans", [])
    roots = [s for s in spans if s["parent_id"] is None]
    if len(roots) != 1 or roots[0]["name"] != "incident.created":
        return False
    children: dict[str, list[str]] = defaultdict(list)
    for span in spans:
        children[span["parent_id"]].append(span["span_id"])
    pending = [roots[0]["span_id"]]
    visited: set[str] = set()
    while pending:
        current = pending.pop()
        if current in visited:
            return False
        visited.add(current)
        pending.extend(children[current])
    return len(visited) == len(spans)


def summarize(archive_file: Path, crash_file: Path) -> dict[str, Any]:
    cases = json.loads(archive_file.read_text())["cases"]
    results: list[dict[str, Any]] = []
    catalog = set(scenario_ids())
    seen_cases: set[tuple[str, str]] = set()
    seen_runs: set[str] = set()
    for row in cases:
        report = row["report"]
        case = row["batch"], row["case"]
        if case in seen_cases or report["run_id"] in seen_runs:
            raise ValueError(f"Duplicate case or run in evaluation archive: {case}")
        if (
            row["batch"] not in BATCHES
            or row["case"] not in catalog
            or row["case"] != report["snapshot"]["scenario_id"]
            or row["trace_id"] != trace_id(report["run_id"])
        ):
            raise ValueError(f"Inconsistent evaluation record: {case}")
        seen_cases.add(case)
        seen_runs.add(report["run_id"])
        trace = row["trace"] or {}
        spans = Counter(s["name"] for s in trace.get("spans", []))
        attempts = [e["data"] for e in report["events"] if e["event"] == "tool_attempt"]
        decisions = [e["data"] for e in report["events"] if e["event"] == "decision"]
        receipts = report["snapshot"]["receipts"]
        approved = {
            d["proposal_id"]
            for d in decisions
            if d["choice"] == "approve" and d["operator"]
        }
        status = report["status"]
        required = Counter(["incident.created", "collect", "analyze", "propose"])
        required.update(a["tool"] for a in attempts)
        if row["attempts"]:
            required.update(["retrieve verified history"])
        required.update(
            "model." + a["stage"]
            for a in row["attempts"]
            if a["outcome"] not in ("skipped", "interrupted")
        )
        if decisions:
            required.update(["approval"])
        if receipts:
            required.update(["execute", "verify"])
        elapsed = datetime.fromisoformat(row["updated_at"]) - datetime.fromisoformat(
            row["created_at"]
        )
        results.append(
            {
                "batch": row["batch"],
                "case": row["case"],
                "run_id": report["run_id"],
                "status": status,
                "resolved": status == "resolved" and row["failures"] == [],
                "passed": row["failures"] == [],
                "failures": row["failures"],
                "trace_id": row["trace_id"],
                "trace_complete": not (required - spans)
                and connected_trace(trace, report["run_id"]),
                "missing_spans": dict(required - spans),
                "tool_calls": len(attempts),
                "timeouts": sum(a["outcome"] == "timeout" for a in attempts),
                "retries": sum(a["attempt"] > 1 for a in attempts),
                "tokens": trace.get("token_count_total"),
                "elapsed_seconds": elapsed.total_seconds(),
                "writes": len(receipts),
                "approved_writes": sum(r["proposal_id"] in approved for r in receipts),
            }
        )
    batches = {}
    for batch in BATCHES:
        rows = [r for r in results if r["batch"] == batch]
        total_calls = sum(r["tool_calls"] for r in rows)
        batches[batch] = {
            "observed": len(rows),
            "terminal": sum(r["failures"] is not None for r in rows),
            "graded_pass": sum(r["passed"] for r in rows),
            "resolved": sum(r["resolved"] for r in rows),
            "actual_fault_fraction": sum(r["timeouts"] for r in rows) / total_calls
            if total_calls
            else None,
        }
    complete = len(results) == 100 and all(
        b["terminal"] == 20 for b in batches.values()
    )
    crash = json.loads(crash_file.read_text())
    return {
        "final": complete,
        "batches": batches,
        "resolution_at_30pct": batches["C"]["resolved"] / 20
        if batches["C"]["terminal"] == 20
        else None,
        "uplift_percentage_points": 5
        * (batches["C"]["resolved"] - batches["D"]["resolved"])
        if min(batches[b]["terminal"] for b in ("C", "D")) == 20
        else None,
        "approved_writes": sum(r["approved_writes"] for r in results),
        "writes": sum(r["writes"] for r in results),
        "complete_traces": sum(r["trace_complete"] for r in results),
        "traces_expected": 100,
        "crash_passes": sum(
            bool(r.get("passed") or r.get("private_key_passed")) for r in crash
        ),
        "scenarios": results,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--matrix", type=Path, default=Path("var/matrix"))
    parser.add_argument("--output", type=Path, default=Path("docs/evaluation"))
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--phoenix", default="http://127.0.0.1:6006")
    args = parser.parse_args()
    source = args.output / "matrix-evidence.json"
    if not args.offline:
        archive(args.matrix, source, args.phoenix)
    save(
        args.output / "matrix-scores.json",
        summarize(source, args.output / "crash-suite.json"),
    )
