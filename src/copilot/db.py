"""Local incident state. Each CLI invocation opens its own connection."""

import hashlib
import json
import sqlite3
import time
from collections.abc import Iterator
from contextlib import closing, contextmanager
from importlib.resources import files
from pathlib import Path
from uuid import uuid4


def schema_text(name: str = "001_initial.sql") -> str:
    bundled = files("copilot").joinpath("migrations", name)
    if bundled.is_file():
        return bundled.read_text(encoding="utf-8")
    return (Path(__file__).resolve().parents[2] / "migrations" / name).read_text(
        encoding="utf-8"
    )


SCHEMA_VERSION = 3


@contextmanager
def open_db(path: Path) -> Iterator[sqlite3.Connection]:
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with closing(sqlite3.connect(path, timeout=10, check_same_thread=False)) as db:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA busy_timeout=10000")
        # SQLite can return BUSY immediately when two fresh connections both
        # upgrade the journal mode, even with a busy timeout configured.
        deadline = time.monotonic() + 10
        while True:
            try:
                db.execute("PRAGMA journal_mode=WAL").fetchone()
                break
            except sqlite3.OperationalError as exc:
                if (
                    getattr(exc, "sqlite_errorcode", 0) & 0xFF != sqlite3.SQLITE_BUSY
                    or time.monotonic() >= deadline
                ):
                    raise
                time.sleep(0.05)
        if db.execute("PRAGMA user_version").fetchone()[0] != SCHEMA_VERSION:
            with db:
                db.execute("BEGIN IMMEDIATE")
                version = db.execute("PRAGMA user_version").fetchone()[0]
                if version == 0:
                    db.execute("PRAGMA defer_foreign_keys=ON")
                    _migrate(db)
                    version = 1
                if version == 1:
                    db.execute(schema_text("002_login_limits.sql"))
                    version = 2
                if version == 2:
                    for statement in schema_text("003_console.sql").split(";"):
                        if statement.strip():
                            db.execute(statement)
                    db.execute(f"PRAGMA user_version={SCHEMA_VERSION}")
                elif version != SCHEMA_VERSION:
                    raise ValueError(
                        f"Unsupported application schema version {version}"
                    )
        yield db


def _create_tables(db: sqlite3.Connection) -> None:
    # executescript would implicitly commit the migration.
    for statement in schema_text().split(";"):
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
