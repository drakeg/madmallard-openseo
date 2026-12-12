"""Small persistent single-install owner account and opaque sessions.

The owner is initialized interactively from the trusted host, never from a
public registration endpoint. No secrets appear in CLI flags or environment.
"""
import argparse
import getpass
import hashlib
import hmac
import os
from pathlib import Path
import secrets
import sqlite3
import time

ITERATIONS = 600_000
SESSION_TTL = 12 * 60 * 60
DB_PATH = Path(os.environ.get("OPENSEO_DB", "/data/open-seo.sqlite3"))


def connect(path=None):
    path = Path(path or DB_PATH)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), timeout=10)
    conn.execute("PRAGMA busy_timeout=10000")
    conn.execute("PRAGMA foreign_keys=ON")
    conn.execute("""CREATE TABLE IF NOT EXISTS accounts (
       id INTEGER PRIMARY KEY,
       email TEXT UNIQUE NOT NULL,
       salt BLOB NOT NULL,
       password_hash BLOB NOT NULL,
       created_at INTEGER NOT NULL
    )""")
    conn.execute("""CREATE TABLE IF NOT EXISTS sessions (
       token_hash BLOB PRIMARY KEY,
       account_id INTEGER NOT NULL REFERENCES accounts(id),
       csrf_token TEXT NOT NULL,
       expires_at INTEGER NOT NULL
    )""")
    conn.commit()
    return conn


def owner_exists(conn):
    return conn.execute("SELECT EXISTS(SELECT 1 FROM accounts)").fetchone()[0] == 1


def create_owner(conn, email, password):
    email = email.strip().lower()
    if len(email) > 254 or len(email) < 5 or "@" not in email or any(c.isspace() for c in email):
        raise ValueError("Invalid owner email")
    if len(password) < 14 or len(password) > 1024:
        raise ValueError("Password must have 14 to 1024 characters")
    salt = os.urandom(32)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, ITERATIONS)
    try:
        with conn:
            conn.execute("INSERT INTO accounts (email,salt,password_hash,created_at) SELECT ?,?,?,? WHERE NOT EXISTS(SELECT 1 FROM accounts)",
                         (email, salt, digest, int(time.time())))
            if conn.execute("SELECT changes()").fetchone()[0] != 1:
                raise ValueError("Owner already initialized; registration is closed")
    except sqlite3.IntegrityError as exc:
        raise ValueError("Owner already initialized") from exc


def authenticate(conn, email, password):
    record = conn.execute("SELECT id,salt,password_hash FROM accounts WHERE email=?", (email.strip().lower(),)).fetchone()
    if not record:
        # Reduce timing difference for unknown emails
        hashlib.pbkdf2_hmac("sha256", password.encode(), bytes(32), ITERATIONS)
        return None
    candidate = hashlib.pbkdf2_hmac("sha256", password.encode(), record[1], ITERATIONS)
    return record[0] if hmac.compare_digest(candidate, record[2]) else None


def create_session(conn, account_id):
    token = secrets.token_urlsafe(32)
    csrf = secrets.token_urlsafe(32)
    with conn:
        conn.execute("DELETE FROM sessions WHERE expires_at < ?", (int(time.time()),))
        conn.execute("INSERT INTO sessions VALUES (?,?,?,?)",
                     (hashlib.sha256(token.encode()).digest(), account_id, csrf, int(time.time()) + SESSION_TTL))
    return token, csrf


def session_for(conn, token):
    if not token or len(token) > 100:
        return None
    row = conn.execute("SELECT account_id,csrf_token FROM sessions WHERE token_hash=? AND expires_at > ?",
                       (hashlib.sha256(token.encode()).digest(), int(time.time()))).fetchone()
    return row


def revoke_session(conn, token):
    if token:
        with conn:
            conn.execute("DELETE FROM sessions WHERE token_hash=?", (hashlib.sha256(token.encode()).digest(),))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["init-owner"])
    parser.add_argument("--email", required=True)
    args = parser.parse_args()
    with connect() as conn:
        if owner_exists(conn):
            parser.error("Owner already initialized; no additional self-registration is allowed")
        password = getpass.getpass("New owner password (14+ characters): ")
        confirm = getpass.getpass("Confirm password: ")
        if password != confirm:
            parser.error("Passwords do not match")
        try:
            create_owner(conn, args.email, password)
        except ValueError as error:
            parser.error(str(error))
        print("Owner account initialized. Registration is now closed.")


if __name__ == "__main__":
    main()
