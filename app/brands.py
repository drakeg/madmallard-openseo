"""Validated single-install brand settings with a bounded SQLite revision history."""
import json
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "branding"))
from validate_brand import validate, ALLOWED  # noqa: E402

def ensure_schema(conn):
    conn.execute("""CREATE TABLE IF NOT EXISTS brand_settings (
       id INTEGER PRIMARY KEY CHECK (id=1),
       config TEXT NOT NULL,
       updated_at INTEGER NOT NULL
    )""")
    conn.execute("""CREATE TABLE IF NOT EXISTS brand_revisions (
       id INTEGER PRIMARY KEY AUTOINCREMENT,
       config TEXT NOT NULL,
       created_at INTEGER NOT NULL
    )""")
    conn.commit()


def current(conn, default):
    ensure_schema(conn)
    row = conn.execute("SELECT config FROM brand_settings WHERE id=1").fetchone()
    return json.loads(row[0]) if row else dict(default)


def save(conn, data):
    errors = validate(data)
    if errors:
        return errors
    ensure_schema(conn)
    compact = json.dumps(data, ensure_ascii=True, sort_keys=True)
    now = int(time.time())
    with conn:
        conn.execute("INSERT INTO brand_revisions(config,created_at) VALUES (?,?)", (compact, now))
        conn.execute("""INSERT INTO brand_settings(id,config,updated_at) VALUES (1,?,?)
                   ON CONFLICT(id) DO UPDATE SET config=excluded.config,updated_at=excluded.updated_at""", (compact, now))
        conn.execute("""DELETE FROM brand_revisions WHERE id NOT IN (
                  SELECT id FROM brand_revisions ORDER BY id DESC LIMIT 20)""")
    return []


def rollback(conn, revision_id):
    ensure_schema(conn)
    row = conn.execute("SELECT config FROM brand_revisions WHERE id=?", (revision_id,)).fetchone()
    if row is None:
        return False
    return not save(conn, json.loads(row[0]))


def recent(conn):
    ensure_schema(conn)
    return conn.execute("SELECT id,created_at FROM brand_revisions ORDER BY id DESC LIMIT 20").fetchall()


def submitted(form):
    # Reject unrecognized inputs to prevent accidentally storing sensitive keys.
    return {k: value.strip() for k, value in form.items() if k in ALLOWED and value.strip()}


def rejected_fields(form):
    return sorted(set(form) - set(ALLOWED) - {"csrf"})
