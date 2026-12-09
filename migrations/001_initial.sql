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
