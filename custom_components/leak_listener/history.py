"""Durable local SQLite event archive, independent of Home Assistant recorder."""
from __future__ import annotations
from contextlib import closing
import hashlib
import json
import sqlite3
from pathlib import Path

class History:
    def __init__(self, path):
        self.path = Path(path)

    def connect(self):
        connection = sqlite3.connect(self.path, timeout=15)
        connection.row_factory = sqlite3.Row
        return connection

    def initialize(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with closing(self.connect()) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY, fingerprint TEXT UNIQUE NOT NULL,
                timestamp REAL NOT NULL, kind TEXT NOT NULL, entity_id TEXT NOT NULL,
                name TEXT NOT NULL, area TEXT NOT NULL, detail TEXT NOT NULL)""")
            db.execute("CREATE INDEX IF NOT EXISTS event_time ON events(timestamp)")

    def append(self, rows):
        # Repeated saves/restarts migrate the same recent rows idempotently.
        with closing(self.connect()) as db, db:
            for row in reversed(rows):
                values = [row.get(k, "") for k in ("timestamp","kind","entity_id","name","area","detail")]
                fingerprint = hashlib.sha256(json.dumps(values, ensure_ascii=False, separators=(",",":")).encode()).hexdigest()
                db.execute("INSERT OR IGNORE INTO events(fingerprint,timestamp,kind,entity_id,name,area,detail) VALUES (?,?,?,?,?,?,?)",
                           [fingerprint, *values])

    def page(self, limit=100, before=None, snapshot=None, kind=None):
        with closing(self.connect()) as db:
            maximum = db.execute("SELECT COALESCE(MAX(id),0) FROM events").fetchone()[0]
            snapshot = min(snapshot, maximum) if snapshot is not None else maximum
            where = ["id <= ?"]
            params = [snapshot]
            if before is not None:
                where.append("id < ?")
                params.append(before)
            if kind:
                where.append("kind = ?")
                params.append(kind)
            total = db.execute("SELECT COUNT(*) FROM events WHERE id <= ?" + (" AND kind = ?" if kind else ""),
                               [snapshot, kind] if kind else [snapshot]).fetchone()[0]
            rows = [dict(r) for r in db.execute("SELECT id,timestamp,kind,entity_id,name,area,detail FROM events WHERE "
                + " AND ".join(where) + " ORDER BY id DESC LIMIT ?", [*params, limit+1])]
            has_more = len(rows) > limit
            rows = rows[:limit]
            return {"rows": rows, "total": total, "snapshot": snapshot,
                    "next_before": rows[-1]["id"] if has_more else None}
