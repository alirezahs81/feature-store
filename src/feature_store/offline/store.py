"""SQLite offline store with point-in-time retrieval."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any


def _entity_key(keys: dict[str, Any]) -> str:
    """Canonical JSON key for entity identity (sorted keys)."""
    return json.dumps(keys, sort_keys=True, default=str)


class OfflineStore:
    """Append-only feature rows in SQLite; query with event_time <= T."""

    def __init__(self, path: str | Path = ":memory:") -> None:
        self.path = str(path)
        self._conn = sqlite3.connect(self.path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._init_schema()

    def _init_schema(self) -> None:
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS feature_rows (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                feature_view TEXT NOT NULL,
                entity_key TEXT NOT NULL,
                event_time REAL NOT NULL,
                values_json TEXT NOT NULL
            )
            """
        )
        self._conn.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_fv_entity_time
            ON feature_rows (feature_view, entity_key, event_time)
            """
        )
        self._conn.commit()

    def write(
        self,
        feature_view: str,
        rows: list[dict[str, Any]],
        *,
        entity_keys: tuple[str, ...],
        timestamp_column: str,
        feature_columns: list[str] | None = None,
    ) -> int:
        """Write feature rows. Each row must include entity keys and timestamp."""
        written = 0
        for row in rows:
            entity = {k: row[k] for k in entity_keys}
            ts = row[timestamp_column]
            if hasattr(ts, "timestamp"):
                ts = float(ts.timestamp())
            else:
                ts = float(ts)
            if feature_columns is None:
                skip = set(entity_keys) | {timestamp_column}
                feats = {k: v for k, v in row.items() if k not in skip}
            else:
                feats = {k: row[k] for k in feature_columns if k in row}
            self._conn.execute(
                """
                INSERT INTO feature_rows (feature_view, entity_key, event_time, values_json)
                VALUES (?, ?, ?, ?)
                """,
                (feature_view, _entity_key(entity), ts, json.dumps(feats, default=str)),
            )
            written += 1
        self._conn.commit()
        return written

    def get_point_in_time(
        self,
        feature_view: str,
        entity: dict[str, Any],
        as_of: float,
    ) -> dict[str, Any] | None:
        """Latest features for entity with event_time <= as_of, or None."""
        cur = self._conn.execute(
            """
            SELECT values_json, event_time FROM feature_rows
            WHERE feature_view = ? AND entity_key = ? AND event_time <= ?
            ORDER BY event_time DESC
            LIMIT 1
            """,
            (feature_view, _entity_key(entity), float(as_of)),
        )
        row = cur.fetchone()
        if row is None:
            return None
        values = json.loads(row["values_json"])
        values["__event_time"] = row["event_time"]
        return values

    def get_latest(
        self,
        feature_view: str,
        entity: dict[str, Any],
    ) -> dict[str, Any] | None:
        cur = self._conn.execute(
            """
            SELECT values_json, event_time FROM feature_rows
            WHERE feature_view = ? AND entity_key = ?
            ORDER BY event_time DESC
            LIMIT 1
            """,
            (feature_view, _entity_key(entity)),
        )
        row = cur.fetchone()
        if row is None:
            return None
        values = json.loads(row["values_json"])
        values["__event_time"] = row["event_time"]
        return values

    def list_entities(self, feature_view: str) -> list[dict[str, Any]]:
        cur = self._conn.execute(
            """
            SELECT DISTINCT entity_key FROM feature_rows WHERE feature_view = ?
            """,
            (feature_view,),
        )
        return [json.loads(r["entity_key"]) for r in cur.fetchall()]

    def count(self, feature_view: str | None = None) -> int:
        if feature_view is None:
            cur = self._conn.execute("SELECT COUNT(*) AS c FROM feature_rows")
        else:
            cur = self._conn.execute(
                "SELECT COUNT(*) AS c FROM feature_rows WHERE feature_view = ?",
                (feature_view,),
            )
        return int(cur.fetchone()["c"])

    def close(self) -> None:
        self._conn.close()
