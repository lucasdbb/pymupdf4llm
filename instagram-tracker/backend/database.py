"""Persistência em SQLite: snapshots das listas para calcular mudanças ao longo do tempo."""
from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from models import Kind, UserEntry

SCHEMA = """
CREATE TABLE IF NOT EXISTS snapshots (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    target TEXT NOT NULL,
    kind TEXT NOT NULL,
    taken_at TEXT NOT NULL,
    total INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_snapshots_target_kind ON snapshots(target, kind, taken_at);

CREATE TABLE IF NOT EXISTS snapshot_entries (
    snapshot_id INTEGER NOT NULL REFERENCES snapshots(id) ON DELETE CASCADE,
    position INTEGER NOT NULL,
    username TEXT NOT NULL,
    user_id INTEGER NOT NULL,
    full_name TEXT NOT NULL DEFAULT '',
    profile_pic_url TEXT NOT NULL DEFAULT '',
    is_private INTEGER NOT NULL DEFAULT 0,
    is_verified INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (snapshot_id, position)
);
CREATE INDEX IF NOT EXISTS idx_entries_snapshot ON snapshot_entries(snapshot_id);
"""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class Database:
    def __init__(self, path: Path) -> None:
        self.path = path
        with self._conn() as conn:
            conn.executescript(SCHEMA)

    @contextmanager
    def _conn(self):
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    # -- escrita ------------------------------------------------------------
    def save_snapshot(self, target: str, kind: Kind, entries: list[UserEntry]) -> int:
        target = target.lower()
        with self._conn() as conn:
            cur = conn.execute(
                "INSERT INTO snapshots (target, kind, taken_at, total) VALUES (?, ?, ?, ?)",
                (target, kind, _now(), len(entries)),
            )
            snapshot_id = cur.lastrowid
            conn.executemany(
                """INSERT INTO snapshot_entries
                   (snapshot_id, position, username, user_id, full_name,
                    profile_pic_url, is_private, is_verified)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                [
                    (
                        snapshot_id, i, e.username, e.user_id, e.full_name,
                        e.profile_pic_url, int(e.is_private), int(e.is_verified),
                    )
                    for i, e in enumerate(entries)
                ],
            )
        return int(snapshot_id)

    # -- leitura ------------------------------------------------------------
    def latest_snapshots(self, target: str, kind: Kind, count: int = 2) -> list[dict]:
        """Metadados dos `count` snapshots mais recentes (mais novo primeiro)."""
        with self._conn() as conn:
            rows = conn.execute(
                """SELECT id, target, kind, taken_at, total FROM snapshots
                   WHERE target = ? AND kind = ?
                   ORDER BY taken_at DESC, id DESC LIMIT ?""",
                (target.lower(), kind, count),
            ).fetchall()
        return [dict(r) for r in rows]

    def snapshot_entries(self, snapshot_id: int) -> list[UserEntry]:
        with self._conn() as conn:
            rows = conn.execute(
                """SELECT username, user_id, full_name, profile_pic_url, is_private, is_verified
                   FROM snapshot_entries WHERE snapshot_id = ? ORDER BY position""",
                (snapshot_id,),
            ).fetchall()
        return [
            UserEntry(
                username=r["username"],
                user_id=r["user_id"],
                full_name=r["full_name"],
                profile_pic_url=r["profile_pic_url"],
                is_private=bool(r["is_private"]),
                is_verified=bool(r["is_verified"]),
            )
            for r in rows
        ]

    def history(self, target: str, limit: int = 50) -> list[dict]:
        with self._conn() as conn:
            rows = conn.execute(
                """SELECT id, kind, taken_at, total FROM snapshots
                   WHERE target = ? ORDER BY taken_at DESC, id DESC LIMIT ?""",
                (target.lower(), limit),
            ).fetchall()
        return [dict(r) for r in rows]

    def tracked_targets(self) -> list[dict]:
        with self._conn() as conn:
            rows = conn.execute(
                """SELECT target, MAX(taken_at) AS last_seen, COUNT(*) AS snapshots
                   FROM snapshots GROUP BY target ORDER BY last_seen DESC"""
            ).fetchall()
        return [dict(r) for r in rows]
