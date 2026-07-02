"""Thin sqlite3 plumbing for game state. No ORM — the schema is small.

ponytail: one shared connection + a write lock. Fine for a single-player demo;
swap to a per-request connection or a pool if this ever serves many games at once.
"""
from __future__ import annotations

import json
import sqlite3
import threading
from typing import Any

from . import config

_conn: sqlite3.Connection | None = None
_lock = threading.Lock()

SCHEMA = """
CREATE TABLE IF NOT EXISTS games (
    id          TEXT PRIMARY KEY,
    day         INTEGER NOT NULL DEFAULT 1,
    seed        INTEGER NOT NULL,
    status      TEXT NOT NULL DEFAULT 'active',
    created_at  TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS chat_messages (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    game_id     TEXT NOT NULL,
    villager    TEXT NOT NULL,
    role        TEXT NOT NULL,          -- 'player' | 'villager'
    content     TEXT NOT NULL,
    day         INTEGER NOT NULL,
    created_at  TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS lineage_events (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    game_id     TEXT NOT NULL,
    day         INTEGER NOT NULL,
    teller      TEXT NOT NULL,          -- villager id, or 'player'
    listener    TEXT NOT NULL,
    text        TEXT NOT NULL,          -- the retold (mutated) text
    rumor_id    TEXT,                   -- classified lineage
    created_at  TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS rumors (
    id          TEXT PRIMARY KEY,
    game_id     TEXT NOT NULL,
    label       TEXT NOT NULL,          -- short human tag
    seed_text   TEXT NOT NULL,          -- original sentence the player whispered
    origin      TEXT NOT NULL,          -- 'player'
    target      TEXT NOT NULL,          -- first villager who heard it
    day_seeded  INTEGER NOT NULL,
    created_at  TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS data_ledger (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    game_id     TEXT NOT NULL,
    villager    TEXT NOT NULL,
    day         INTEGER NOT NULL,
    data_id     TEXT NOT NULL           -- cognee data id (for moonshine forget)
);
CREATE TABLE IF NOT EXISTS events_log (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    game_id     TEXT NOT NULL,
    day         INTEGER NOT NULL,
    kind        TEXT NOT NULL,          -- 'night' | 'moonshine' | 'seed'
    text        TEXT NOT NULL,
    created_at  TEXT NOT NULL
);
-- Only used by the mock memory backend; real cognee stores memory in the cloud.
CREATE TABLE IF NOT EXISTS memory_items (
    id          TEXT PRIMARY KEY,
    game_id     TEXT NOT NULL,
    villager    TEXT NOT NULL,
    text        TEXT NOT NULL,
    day         INTEGER NOT NULL,
    source      TEXT NOT NULL DEFAULT 'player',
    weight      REAL NOT NULL DEFAULT 1.0,
    created_at  TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_chat ON chat_messages(game_id, villager, id);
CREATE INDEX IF NOT EXISTS idx_lineage ON lineage_events(game_id, day);
CREATE INDEX IF NOT EXISTS idx_ledger ON data_ledger(game_id, villager, day);
CREATE INDEX IF NOT EXISTS idx_mem ON memory_items(game_id, villager);
"""


def conn() -> sqlite3.Connection:
    global _conn
    if _conn is None:
        _conn = sqlite3.connect(config.DB_PATH, check_same_thread=False)
        _conn.row_factory = sqlite3.Row
        _conn.executescript(SCHEMA)
        _conn.commit()
    return _conn


def execute(sql: str, params: tuple = ()) -> sqlite3.Cursor:
    with _lock:
        c = conn().execute(sql, params)
        conn().commit()
        return c


def query(sql: str, params: tuple = ()) -> list[sqlite3.Row]:
    with _lock:
        return conn().execute(sql, params).fetchall()


def query_one(sql: str, params: tuple = ()) -> sqlite3.Row | None:
    with _lock:
        return conn().execute(sql, params).fetchone()


def row_to_dict(row: sqlite3.Row | None) -> dict[str, Any] | None:
    return dict(row) if row is not None else None


def rows_to_dicts(rows: list[sqlite3.Row]) -> list[dict[str, Any]]:
    return [dict(r) for r in rows]


# tiny JSON helpers for list/dict columns stored as TEXT
def dumps(x: Any) -> str:
    return json.dumps(x, ensure_ascii=False)


def loads(s: str | None, default: Any = None) -> Any:
    if not s:
        return default
    try:
        return json.loads(s)
    except Exception:
        return default
