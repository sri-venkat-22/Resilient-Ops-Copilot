CREATE TABLE login_limits (
    source_hash TEXT PRIMARY KEY,
    started INTEGER NOT NULL,
    attempts INTEGER NOT NULL CHECK(attempts > 0)
);
