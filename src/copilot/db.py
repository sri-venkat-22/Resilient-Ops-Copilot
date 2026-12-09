"""Local incident state. Each CLI invocation opens its own connection."""

import hashlib
import json
import sqlite3
from collections.abc import Iterator
from contextlib import closing, contextmanager
from pathlib import Path
from uuid import uuid4

SCHEMA = """
CREATE TABLE IF NOT EXISTS workflow_requests (
    run_id TEXT NOT NULL PRIMARY KEY, scenario_json TEXT, finished INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS run_settings (
    run_id TEXT NOT NULL PRIMARY KEY REFERENCES workflow_requests(run_id),
    policy_json TEXT NOT NULL, prompt_json TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS diagnosis_requests (
    run_id TEXT NOT NULL PRIMARY KEY REFERENCES workflow_requests(run_id), model TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS model_circuits (
    endpoint TEXT NOT NULL, model TEXT NOT NULL, failures INTEGER NOT NULL,
    open_until REAL NOT NULL, PRIMARY KEY(endpoint,model)
);
CREATE TABLE IF NOT EXISTS model_attempts (
    run_id TEXT NOT NULL REFERENCES workflow_requests(run_id), stage TEXT NOT NULL,
    model TEXT NOT NULL, started_at REAL NOT NULL, circuit TEXT NOT NULL,
    outcome TEXT NOT NULL, detail TEXT NOT NULL DEFAULT '', review_json TEXT,
    PRIMARY KEY(run_id,stage)
);
CREATE TABLE IF NOT EXISTS runs (
    id TEXT NOT NULL PRIMARY KEY, scenario_id TEXT NOT NULL, fixture_version TEXT NOT NULL,
    status TEXT NOT NULL CHECK(status IN (
        'queued','investigating','awaiting_approval','executing','verifying',
        'resolved','rejected','escalated')),
    summary TEXT NOT NULL, proposal_id TEXT UNIQUE, proposal_json TEXT CHECK(json_valid(proposal_json) OR proposal_json IS NULL),
    creator_id TEXT REFERENCES users(id), request_key TEXT, request_hash TEXT,
    config_json TEXT CHECK(config_json IS NULL OR json_valid(config_json)),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    UNIQUE(creator_id, request_key)
);
CREATE TABLE IF NOT EXISTS resources (
    run_id TEXT NOT NULL REFERENCES runs(id),
    resource_id TEXT NOT NULL,
    kind TEXT NOT NULL,
    state_json TEXT NOT NULL CHECK(json_valid(state_json)),
    version INTEGER NOT NULL DEFAULT 1 CHECK(version > 0),
    PRIMARY KEY(run_id, resource_id)
);
CREATE TABLE IF NOT EXISTS decisions (
    proposal_id TEXT NOT NULL PRIMARY KEY REFERENCES proposals(id),
    choice TEXT NOT NULL CHECK(choice IN ('approve','reject')),
    operator TEXT NOT NULL, decided_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    actor_id TEXT NOT NULL REFERENCES users(id), decision TEXT NOT NULL CHECK(decision IN ('approve','reject')),
    plan_hash TEXT NOT NULL, CHECK(choice=decision)
);
CREATE TABLE IF NOT EXISTS receipts (
    proposal_id TEXT NOT NULL PRIMARY KEY REFERENCES proposals(id),
    action_json TEXT NOT NULL CHECK(json_valid(action_json)), committed_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    result_json TEXT NOT NULL CHECK(json_valid(result_json))
);
CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY, run_id TEXT NOT NULL REFERENCES runs(id),
    event TEXT NOT NULL, data_json TEXT NOT NULL CHECK(json_valid(data_json)), at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    event_key TEXT NOT NULL, kind TEXT NOT NULL, trace_id TEXT NOT NULL,
    UNIQUE(run_id, event_key)
);
CREATE INDEX IF NOT EXISTS events_by_run ON events(run_id, id);

CREATE TABLE IF NOT EXISTS users (
    id TEXT NOT NULL PRIMARY KEY,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK(role IN ('operator','auditor')),
    active INTEGER NOT NULL DEFAULT 1 CHECK(active IN (0,1))
);
CREATE TABLE IF NOT EXISTS sessions (
    token_hash TEXT NOT NULL PRIMARY KEY,
    user_id TEXT NOT NULL REFERENCES users(id),
    csrf_hash TEXT NOT NULL,
    expires_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS sessions_by_expiry ON sessions(expires_at);
CREATE TABLE IF NOT EXISTS proposals (
    id TEXT NOT NULL PRIMARY KEY,
    run_id TEXT NOT NULL REFERENCES runs(id),
    revision INTEGER NOT NULL CHECK(revision > 0),
    tool TEXT NOT NULL,
    args_json TEXT NOT NULL CHECK(json_valid(args_json)),
    preconditions_json TEXT NOT NULL CHECK(json_valid(preconditions_json)),
    evidence_json TEXT NOT NULL CHECK(json_valid(evidence_json)),
    runbook_id TEXT NOT NULL,
    plan_hash TEXT NOT NULL,
    UNIQUE(run_id, revision)
);
CREATE TABLE IF NOT EXISTS reports (
    run_id TEXT NOT NULL PRIMARY KEY REFERENCES runs(id),
    outcome TEXT NOT NULL,
    summary TEXT NOT NULL,
    evidence_json TEXT NOT NULL CHECK(json_valid(evidence_json)),
    created_at TEXT NOT NULL
);
"""


SCHEMA_VERSION = 1


@contextmanager
def open_db(path: Path) -> Iterator[sqlite3.Connection]:
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with closing(sqlite3.connect(path, timeout=10, check_same_thread=False)) as db:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA busy_timeout=10000")
        db.execute("PRAGMA journal_mode=WAL")
        if db.execute("PRAGMA user_version").fetchone()[0] != SCHEMA_VERSION:
            with db:
                db.execute("BEGIN IMMEDIATE")
                version = db.execute("PRAGMA user_version").fetchone()[0]
                if version == 0:
                    db.execute("PRAGMA defer_foreign_keys=ON")
                    _migrate(db)
                    db.execute(f"PRAGMA user_version={SCHEMA_VERSION}")
                elif version != SCHEMA_VERSION:
                    raise ValueError(
                        f"Unsupported application schema version {version}"
                    )
        yield db


def _create_tables(db: sqlite3.Connection) -> None:
    # executescript would implicitly commit the migration.
    for statement in SCHEMA.split(";"):
        if statement.strip():
            db.execute(statement)
    db.execute(
        "CREATE INDEX IF NOT EXISTS runs_by_status_created ON runs(status,created_at)"
    )
    db.execute("""CREATE VIEW controls AS SELECT run_id,state_json AS reading_json
                  FROM resources WHERE kind='dependency'""")
    db.execute("""CREATE TRIGGER update_control INSTEAD OF UPDATE OF reading_json ON controls
                  BEGIN UPDATE resources SET state_json=NEW.reading_json,version=version+1
                        WHERE run_id=OLD.run_id AND kind='dependency'; END""")


def _migrate_accounts(db: sqlite3.Connection, tables: set[str]) -> None:
    if "web_users" in tables:
        db.execute("""INSERT OR IGNORE INTO users(id,username,password_hash,role)
                  SELECT lower(hex(randomblob(16))),username,password_hash,role FROM web_users""")
    for session in db.execute("SELECT token_hash,csrf_hash FROM sessions").fetchall():
        db.execute(
            "UPDATE sessions SET csrf_hash=? WHERE token_hash=?",
            (
                hashlib.sha256(session["csrf_hash"].encode()).hexdigest(),
                session["token_hash"],
            ),
        )
    if "web_sessions" in tables:
        # Older sessions only retained the cookie hash. Bind their CSRF value
        # when the holder next presents the original cookie.
        db.execute("""INSERT OR IGNORE INTO sessions(token_hash,user_id,csrf_hash,expires_at)
                      SELECT s.token_hash,u.id,'',strftime('%Y-%m-%dT%H:%M:%fZ',s.expires_at,'unixepoch')
                      FROM web_sessions s JOIN users u USING(username) WHERE s.expires_at>unixepoch()""")


def _migrate(db: sqlite3.Connection) -> None:
    tables = {
        r[0] for r in db.execute("SELECT name FROM sqlite_schema WHERE type='table'")
    }
    if "runs" not in tables:
        _create_tables(db)
        _migrate_accounts(db, tables)
        return
    # Stage the related tables together so old status checks, aggregate resources
    # and proposal foreign keys can be replaced even on populated databases.
    ordered = (
        "decisions",
        "receipts",
        "events",
        "resources",
        "controls",
        "reports",
        "proposals",
        "runs",
    )
    indexes = list(
        db.execute(
            "SELECT tbl_name,sql FROM sqlite_schema WHERE type IN ('index','trigger') AND sql IS NOT NULL"
        )
    )
    for table in ordered:
        if table in tables:
            db.execute(f"CREATE TEMP TABLE old_{table} AS SELECT * FROM {table}")
            db.execute(f"DROP TABLE {table}")
    _create_tables(db)
    _migrate_accounts(db, tables)
    now = db.execute("SELECT strftime('%Y-%m-%dT%H:%M:%fZ','now')").fetchone()[0]

    def rows(table: str) -> Iterator[dict[str, object]]:
        if table in tables:
            for row in db.execute(f"SELECT * FROM old_{table}"):
                yield dict(row)

    def insert(table: str, record: dict[str, object]) -> None:
        fields = ",".join(record)
        placeholders = ",".join("?" for _ in record)
        db.execute(
            f"INSERT INTO {table} ({fields}) VALUES ({placeholders})",
            tuple(record.values()),
        )

    for run in rows("runs"):
        run["created_at"] = run.get("created_at") or now
        run["updated_at"] = run.get("updated_at") or run["created_at"]
        insert("runs", run)
    for proposal in rows("proposals"):
        insert("proposals", proposal)
    for row in db.execute("""SELECT * FROM runs WHERE proposal_json IS NOT NULL
                             AND proposal_id NOT IN (SELECT id FROM proposals)"""):
        plan = json.loads(row["proposal_json"])
        db.execute(
            "INSERT INTO proposals VALUES (?,?,1,?,?,?,?,?,?)",
            (
                row["proposal_id"],
                row["id"],
                plan["action"]["tool"],
                json.dumps(plan["action"]["args"]),
                json.dumps(plan["requires"]),
                json.dumps(plan["evidence_ids"]),
                plan["runbook_id"],
                row["proposal_id"],
            ),
        )
    for resource in rows("resources"):
        if "job_json" in resource:
            for kind, field, prefix in (
                ("job", "job_id", ""),
                ("settlement", "job_id", "settlement:"),
                ("file", "name", "file:"),
            ):
                state = resource[kind + "_json"]
                key = (json.loads(str(state)) or {}).get(field, "unknown")
                db.execute(
                    "INSERT INTO resources VALUES (?,?,?,?,1)",
                    (resource["run_id"], prefix + key, kind, state),
                )
        else:
            insert("resources", resource)
    for control in rows("controls"):
        db.execute(
            """INSERT OR REPLACE INTO resources VALUES (?,?,'dependency',?,1)""",
            (
                control["run_id"],
                "control:" + json.loads(str(control["reading_json"]))["evidence_id"],
                control["reading_json"],
            ),
        )
    for decision in rows("decisions"):
        if not decision.get("actor_id"):
            decision["actor_id"] = local_actor(db, str(decision["operator"]))
        decision["decision"] = decision["choice"]
        decision["plan_hash"] = decision["proposal_id"]
        insert("decisions", decision)
    for receipt in rows("receipts"):
        if not receipt.get("result_json"):
            states = {
                r["kind"]: json.loads(r["state_json"])
                for r in db.execute(
                    """SELECT kind,state_json FROM resources JOIN proposals USING(run_id)
                   WHERE proposals.id=? AND kind IN ('job','settlement')""",
                    (receipt["proposal_id"],),
                )
            }
            receipt["result_json"] = json.dumps(states)
        insert("receipts", receipt)
    for event in rows("events"):
        event["kind"] = event.get("kind") or event["event"]
        event["event_key"] = event.get("event_key") or str(uuid4())
        event["trace_id"] = event.get("trace_id") or event["run_id"]
        insert("events", event)
    for report in rows("reports"):
        insert("reports", report)
    for row in db.execute("""SELECT * FROM runs WHERE status IN ('resolved','rejected','escalated')
                             AND id NOT IN (SELECT run_id FROM reports)"""):
        evidence = [
            {"kind": e[0], "data": json.loads(e[1])}
            for e in db.execute(
                "SELECT kind,data_json FROM events WHERE run_id=? ORDER BY id",
                (row["id"],),
            )
        ]
        db.execute(
            "INSERT INTO reports VALUES (?,?,?,?,?)",
            (
                row["id"],
                row["status"],
                row["summary"],
                json.dumps(evidence),
                row["updated_at"],
            ),
        )
    db.execute("""UPDATE runs SET status='verifying' WHERE status='executing'
                  AND proposal_id IN (SELECT proposal_id FROM receipts)""")
    db.execute("""UPDATE runs SET status='executing' WHERE status='awaiting_approval'
                  AND proposal_id IN (SELECT proposal_id FROM decisions WHERE decision='approve')""")
    for table, sql in indexes:
        if table in ordered:
            db.execute(
                sql.replace("CREATE INDEX ", "CREATE INDEX IF NOT EXISTS ", 1).replace(
                    "CREATE UNIQUE INDEX ", "CREATE UNIQUE INDEX IF NOT EXISTS ", 1
                )
            )
    if db.execute("PRAGMA foreign_key_check").fetchone():
        raise ValueError("Migration found orphaned incident records.")


def local_actor(db: sqlite3.Connection, operator: str) -> str:
    username = "local:" + operator
    db.execute(
        "INSERT OR IGNORE INTO users VALUES (?,?,?,'operator',0)",
        (str(uuid4()), username, "!"),
    )
    return str(
        db.execute("SELECT id FROM users WHERE username=?", (username,)).fetchone()[0]
    )
