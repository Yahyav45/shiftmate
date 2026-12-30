"""SQLite storage layer.

A single file database keeps ShiftMate zero-config: no database server,
no pip installs. ``sqlite3.Row`` lets the rest of the code treat rows
like dicts.
"""

from __future__ import annotations

import os
import sqlite3

DEFAULT_DB_PATH = os.environ.get("SHIFTMATE_DB", "shiftmate.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS shifts (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    date       TEXT NOT NULL,
    shift_type TEXT NOT NULL CHECK (shift_type IN ('morning','evening','night','off')),
    start_time TEXT,
    end_time   TEXT,
    notes      TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS sleep_logs (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    start_datetime TEXT NOT NULL,
    end_datetime   TEXT NOT NULL,
    notes          TEXT NOT NULL DEFAULT '',
    created_at     TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_shifts_date ON shifts(date);
CREATE INDEX IF NOT EXISTS idx_sleep_start ON sleep_logs(start_datetime);
"""


def connect(db_path=DEFAULT_DB_PATH):
    """Open a connection (creating the schema if needed) and return it.

    Pass ``":memory:"`` in tests for a throwaway database.
    """
    conn = sqlite3.connect(db_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    conn.commit()
    return conn
