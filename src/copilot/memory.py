"""Index verified settlement reports locally; SQLite remains the source of truth."""

import hashlib
import json
import os
import sqlite3
from collections.abc import Sequence
from pathlib import Path

import httpx
from pydantic import TypeAdapter

from .operations.diagnosis import Preconditions, diagnose
from .operations.fixtures import Record, memory_seed
from .operations.investigation import Investigation
from .operations.outcome import ObservedOutcome


class Prior(Record):
    run_id: str
    scenario_id: str
    runbook_id: str
    summary: str


def verified_reports(
    db: sqlite3.Connection, current_run: str, book: str
) -> list[Prior]:
    rows = db.execute(
        """SELECT r.id, r.scenario_id, r.proposal_id, t.summary, t.evidence_json, c.action_json
           FROM reports t JOIN runs r ON r.id=t.run_id LEFT JOIN proposals p ON p.id=r.proposal_id
           LEFT JOIN decisions d ON d.proposal_id=p.id AND d.decision='approve' AND d.plan_hash=p.plan_hash
           LEFT JOIN receipts c ON c.proposal_id=d.proposal_id
           WHERE t.outcome='resolved' AND r.status='resolved' AND r.id<>?
             AND (r.proposal_id IS NULL OR (p.runbook_id=? AND c.proposal_id IS NOT NULL))
           ORDER BY t.created_at DESC""",
        (current_run, book),
    )
    results = []
    for row in rows:
        evidence = {e["kind"]: e["data"] for e in json.loads(row["evidence_json"])}
        if evidence.get("read_runbook", {}).get("runbook_id") != book:
            continue
        if row["proposal_id"] is None:
            # Ledger reconciliation can verify settlement without a write.
            required = {
                "get_job_status",
                "get_settlement_summary",
                "check_file",
                "read_control",
            }
            if not required.issubset(evidence):
                continue
            state = Preconditions(
                job=evidence["get_job_status"],
                settlement=evidence["get_settlement_summary"],
                file=evidence["check_file"],
                control=evidence["read_control"],
            )
            if diagnose(book, state).status == "resolved":
                results.append(
                    Prior(
                        run_id=row["id"],
                        scenario_id=row["scenario_id"],
                        runbook_id=book,
                        summary=row["summary"],
                    )
                )
            continue
        if "verify" not in evidence:
            continue
        observed = ObservedOutcome.model_validate(evidence["verify"])
        batch = observed.settlement
        if (
            observed.job.status != "succeeded"
            or batch.settled != batch.total
            or len(observed.receipts) != 1
            or observed.receipts[0].proposal_id != row["proposal_id"]
            or observed.receipts[0].action.model_dump()
            != json.loads(row["action_json"])
        ):
            continue
        logs = evidence.get("read_logs", [])
        symptom = logs[-1]["message"][:180] if logs else ""
        action = observed.receipts[0].action.tool
        summary = (
            f"{evidence['read_runbook']['title']}. {symptom} "
            f"Approved {action} on {batch.job_id}; verified {batch.settled}/{batch.total} settled."
        )
        results.append(
            Prior(
                run_id=row["id"],
                scenario_id=row["scenario_id"],
                runbook_id=book,
                summary=summary,
            )
        )
    return results


def retrieve(
    db: sqlite3.Connection, current_run: str, evidence: Investigation, base_url: str
) -> list[Prior]:
    import chromadb

    book = evidence.runbook.runbook_id
    seeds = TypeAdapter(list[Prior]).validate_json(memory_seed())
    by_id = {
        p.run_id: p for p in seeds if p.runbook_id == book and p.run_id != current_run
    }
    by_id.update((p.run_id, p) for p in verified_reports(db, current_run, book))
    reports = list(by_id.values())
    if not reports:
        return []
    app = Path(db.execute("PRAGMA database_list").fetchone()["file"])
    store = Path(os.environ.get("CHROMA_PATH") or app.with_suffix(".chroma"))
    client = chromadb.PersistentClient(path=str(store))
    index = client.get_or_create_collection(
        "verified_incidents_minilm_v1",
        metadata={"hnsw:space": "cosine"},
        embedding_function=None,
    )
    saved = index.get(ids=list(by_id), include=["metadatas"])
    known = dict(zip(saved["ids"], saved["metadatas"] or [], strict=True))
    hashes = {r.run_id: hashlib.sha256(r.summary.encode()).hexdigest() for r in reports}
    missing = [
        r
        for r in reports
        if (known.get(r.run_id) or {}).get("hash") != hashes[r.run_id]
    ]
    query = " ".join(
        [evidence.runbook.title, *(entry.message for entry in evidence.logs[-2:])]
    )

    def embed(texts: list[str]) -> list[Sequence[float] | Sequence[int]]:
        response = httpx.post(
            base_url + "/api/embed",
            json={"model": "all-minilm", "input": texts},
            timeout=60,
        )
        response.raise_for_status()
        vectors: list[Sequence[float] | Sequence[int]] = response.json()["embeddings"]
        if len(vectors) != len(texts):
            raise ValueError("Missing incident embedding")
        return vectors

    for offset in range(0, len(missing), 32):
        chunk = missing[offset : offset + 32]
        index.upsert(
            ids=[r.run_id for r in chunk],
            metadatas=[{"hash": hashes[r.run_id]} for r in chunk],
            embeddings=embed([r.summary for r in chunk]),
        )
    matches = index.query(
        query_embeddings=embed([query]),
        ids=list(by_id),
        n_results=min(3, len(reports)),
        include=["distances"],
    )
    distances = matches["distances"]
    if distances is None:
        raise ValueError("Missing incident similarity scores")
    from .telemetry import emit

    emit(
        "memory_results",
        runbook=book,
        matches=[
            {
                **by_id[rid].model_dump(),
                "similarity": 1 - distance,
                "eligible": distance < 0.65,
            }
            for rid, distance in zip(matches["ids"][0], distances[0], strict=True)
        ],
    )
    return [
        by_id[rid]
        for rid, distance in zip(matches["ids"][0], distances[0], strict=True)
        if distance < 0.65
    ]
