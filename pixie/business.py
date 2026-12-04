"""Business tools: customer records and email, built on PIXIE's tools."""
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
            """CREATE TABLE IF NOT EXISTS customers (
                   id INTEGER PRIMARY KEY AUTOINCREMENT,
                   name TEXT NOT NULL,
                   contact TEXT NOT NULL,
                   channel TEXT NOT NULL DEFAULT 'email',
                   notes TEXT DEFAULT '',
                   created_at TEXT NOT NULL
               )"""
        )


_init()


def add_customer(name: str, contact: str, channel: str = "email", notes: str = "") -> str:
    with _lock, _connect() as conn:
        conn.execute(
            "INSERT INTO customers (name, contact, channel, notes, created_at) VALUES (?, ?, ?, ?, ?)",
            (name, contact, channel, notes, datetime.now(timezone.utc).isoformat()),
        )
    return f"customer '{name}' saved ({channel}: {contact})"


def find_customers(query: str = "") -> str:
    with _connect() as conn:
        if query.strip():
            rows = conn.execute(
                """SELECT name, contact, channel, notes FROM customers
                   WHERE name LIKE ? OR contact LIKE ? OR notes LIKE ?
                   ORDER BY id DESC LIMIT 20""",
                (f"%{query}%", f"%{query}%", f"%{query}%"),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT name, contact, channel, notes FROM customers ORDER BY id DESC LIMIT 20"
            ).fetchall()
    if not rows:
        return "No customers found."
    return "\n".join(f"- {n} | {c} ({ch})" + (f" | {notes}" if notes else "") for n, c, ch, notes in rows)


def email_configured() -> bool:
    return bool(config.SMTP_HOST and config.SMTP_USER and config.SMTP_PASS)
