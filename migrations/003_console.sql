CREATE TABLE llm_exchanges (
 run_id TEXT NOT NULL REFERENCES runs(id), stage TEXT NOT NULL,
 trace_id TEXT NOT NULL, payload TEXT NOT NULL CHECK(json_valid(payload)),
 created_at INTEGER NOT NULL DEFAULT(unixepoch()), PRIMARY KEY(run_id,stage)
);
CREATE INDEX captures_by_time ON llm_exchanges(created_at);
CREATE TABLE evaluations (
 id TEXT PRIMARY KEY, creator TEXT NOT NULL REFERENCES users(id),
 config TEXT NOT NULL CHECK(json_valid(config)), status TEXT NOT NULL,
 results TEXT NOT NULL DEFAULT '[]' CHECK(json_valid(results)), error TEXT,
 created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);
