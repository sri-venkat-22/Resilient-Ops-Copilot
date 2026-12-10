import hashlib
import os
import secrets
import sqlite3
import time
from datetime import UTC, datetime
from uuid import uuid4

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import HTTPException, Request, Response

hasher = PasswordHasher()
SESSION_SECONDS = 8 * 3600


def digest(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def create_user(
    db: sqlite3.Connection, username: str, password: str, role: str
) -> None:
    if not username.strip() or not password:
        raise ValueError("Username and password are required.")
    with db:
        user_id = str(uuid4())
        password_hash = hasher.hash(password)
        db.execute(
            "INSERT INTO users(id,username,password_hash,role,active) VALUES (?,?,?,?,1)",
            (user_id, username, password_hash, role),
        )


def sign_in(
    db: sqlite3.Connection, username: str, password: str, source: str = "local"
) -> str | None:
    # Reserve before password verification so concurrent requests share the limit.
    now = int(time.time())
    source_hash = digest(source)
    with db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("DELETE FROM login_limits WHERE started <= ?", (now - 60,))
        count = db.execute(
            "SELECT attempts FROM login_limits WHERE source_hash=?", (source_hash,)
        ).fetchone()
        if count and count[0] >= 10:
            raise HTTPException(
                429, "Too many sign-in attempts. Retry after one minute."
            )
        db.execute(
            """INSERT INTO login_limits VALUES (?, ?, 1)
                      ON CONFLICT(source_hash) DO UPDATE SET attempts=attempts+1""",
            (source_hash, now),
        )
    row = db.execute(
        "SELECT id,password_hash FROM users WHERE username=? AND active=1", (username,)
    ).fetchone()
    if not row:
        return None
    try:
        hasher.verify(row["password_hash"], password)
    except VerifyMismatchError:
        return None
    token = secrets.token_urlsafe(32)
    with db:
        expiry = datetime.fromtimestamp(time.time() + SESSION_SECONDS, UTC)
        expiry_text = expiry.isoformat(timespec="milliseconds").replace("+00:00", "Z")
        db.execute(
            "DELETE FROM sessions WHERE expires_at<=strftime('%Y-%m-%dT%H:%M:%fZ','now')"
        )
        db.execute(
            "INSERT INTO sessions(token_hash,user_id,csrf_hash,expires_at) VALUES (?,?,?,?)",
            (digest(token), row["id"], digest(csrf_token(token)), expiry_text),
        )
    return token


COOKIE = "copilot_session"


def csrf_token(token: str) -> str:
    return digest("form:" + token)


def identity(db: sqlite3.Connection, token: str) -> dict[str, str] | None:
    row = db.execute(
        """SELECT users.id,username,role,csrf_hash FROM sessions JOIN users ON users.id=user_id
           WHERE token_hash=? AND active=1 AND expires_at>strftime('%Y-%m-%dT%H:%M:%fZ','now')""",
        (digest(token),),
    ).fetchone()
    if row is None:
        return None
    user = {**dict(row), "csrf": csrf_token(token)}
    if not user["csrf_hash"]:
        user["csrf_hash"] = digest(user["csrf"])
        with db:
            db.execute(
                "UPDATE sessions SET csrf_hash=? WHERE token_hash=? AND csrf_hash=''",
                (user["csrf_hash"], digest(token)),
            )
    return user


def revoke(db: sqlite3.Connection, token: str) -> None:
    with db:
        db.execute("DELETE FROM sessions WHERE token_hash=?", (digest(token),))


def set_cookie(request: Request, response: Response, token: str) -> None:
    response.set_cookie(
        COOKIE,
        token,
        max_age=SESSION_SECONDS,
        httponly=True,
        samesite="strict",
        secure=request.url.scheme == "https"
        or os.environ.get("COOKIE_SECURE", "").lower() == "true",
    )
