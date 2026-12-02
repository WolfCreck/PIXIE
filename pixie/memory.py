"""SQLite + FTS5 memory so PIXIE remembers facts and preferences."""
import sqlite3
import threading
from datetime import datetime, timezone

from . import config

_lock = threading.Lock()


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(config.MEMORY_DB_PATH)
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def _init() -> None:
    with _lock, _connect() as conn:
        conn.execute(
            """CREATE TABLE IF NOT EXISTS facts (
                   id INTEGER PRIMARY KEY AUTOINCREMENT,
                   content TEXT NOT NULL,
                   created_at TEXT NOT NULL
               )"""
        )
        conn.execute(
            """CREATE VIRTUAL TABLE IF NOT EXISTS facts_fts USING fts5(
                   content, facts_id UNINDEXED
               )"""
        )


_init()


def remember(text: str) -> None:
    text = text.strip()
    if not text:
        return
    with _lock, _connect() as conn:
        cur = conn.execute(
            "INSERT INTO facts (content, created_at) VALUES (?, ?)",
            (text, datetime.now(timezone.utc).isoformat()),
        )
        conn.execute(
            "INSERT INTO facts_fts (content, facts_id) VALUES (?, ?)",
            (text, cur.lastrowid),
        )


def recall(query: str, limit: int = 5) -> list[str]:
    terms = " OR ".join(w for w in query.split() if w.isalnum())
    if not terms:
        return []
    with _connect() as conn:
        rows = conn.execute(
            """SELECT f.content FROM facts f
               JOIN facts_fts t ON t.facts_id = f.id
               WHERE facts_fts MATCH ?
               ORDER BY rank LIMIT ?""",
            (terms, limit),
        ).fetchall()
    return [r[0] for r in rows]


def recent(limit: int = 10) -> list[str]:
    with _connect() as conn:
        rows = conn.execute(
            "SELECT content FROM facts ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
    return [r[0] for r in rows]


def context_block() -> str:
    facts = recent(10)
    if not facts:
        return ""
    return "\n".join(f"- {f}" for f in facts)
