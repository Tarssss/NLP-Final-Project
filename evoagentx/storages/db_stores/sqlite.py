from __future__ import annotations

import json
import sqlite3
import uuid
from contextlib import closing
from pathlib import Path
from typing import Any
from ...core.base_config import BaseConfig
from ..base import StorageHandler


class SQLiteStore(BaseConfig, StorageHandler):
    """Collection-scoped JSON records with transactional legacy migration.

    WAL permits concurrent readers and the busy timeout handles bounded writer
    contention. A separate indexed run_id column accelerates trace lookups;
    remaining filters retain the generic Python equality semantics.
    """

    db_path: Path = Path("evoagentx.db")

    @staticmethod
    def _create_table(conn: sqlite3.Connection, name: str) -> None:
        # name is internal, never user input.
        conn.execute(
            f"CREATE TABLE {name} (collection TEXT NOT NULL, id TEXT NOT NULL, "
            "data TEXT NOT NULL, run_id TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP, "
            "PRIMARY KEY(collection, id))"
        )

    def _conn(self) -> sqlite3.Connection:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(self.db_path, timeout=30)
        try:
            conn.execute("PRAGMA busy_timeout=30000")
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("BEGIN IMMEDIATE")
            columns = conn.execute("PRAGMA table_info(store)").fetchall()
            if not columns:
                self._create_table(conn, "store")
            else:
                primary_key = [row[1] for row in sorted(columns, key=lambda row: row[5]) if row[5]]
                if primary_key != ["collection", "id"]:
                    # SQLite DDL is transactional here: failures retain the old table.
                    self._create_table(conn, "store_v2_migration")
                    rows = conn.execute("SELECT collection,id,data,created_at FROM store").fetchall()
                    for collection, doc_id, payload, created_at in rows:
                        try:
                            data = json.loads(payload)
                            run_id = data.get("run_id") if isinstance(data, dict) else None
                        except (json.JSONDecodeError, TypeError):
                            run_id = None
                        conn.execute(
                            "INSERT INTO store_v2_migration(collection,id,data,run_id,created_at) "
                            "VALUES(?,?,?,?,?)",
                            (collection or "", str(doc_id), payload,
                             str(run_id) if run_id is not None else None, created_at),
                        )
                    conn.execute("DROP TABLE store")
                    conn.execute("ALTER TABLE store_v2_migration RENAME TO store")
                elif "run_id" not in {row[1] for row in columns}:
                    conn.execute("ALTER TABLE store ADD COLUMN run_id TEXT")
                    for collection, doc_id, payload in conn.execute("SELECT collection,id,data FROM store").fetchall():
                        data = json.loads(payload)
                        run_id = data.get("run_id") if isinstance(data, dict) else None
                        conn.execute("UPDATE store SET run_id=? WHERE collection=? AND id=?",
                                     (str(run_id) if run_id is not None else None, collection, doc_id))
            conn.execute("CREATE INDEX IF NOT EXISTS store_collection_run ON store(collection,run_id)")
            conn.commit()
            return conn
        except Exception:
            conn.rollback()
            conn.close()
            raise

    def save(self, collection: str, data: dict[str, Any]) -> str:
        doc_id = str(data.get("id") or uuid.uuid4().hex[:16])
        payload = json.dumps(data, ensure_ascii=False, allow_nan=False)
        run_id = data.get("run_id")
        with closing(self._conn()) as conn, conn:
            conn.execute(
                "INSERT INTO store(collection,id,data,run_id) VALUES(?,?,?,?) "
                "ON CONFLICT(collection,id) DO UPDATE SET data=excluded.data, run_id=excluded.run_id",
                (collection, doc_id, payload, str(run_id) if run_id is not None else None),
            )
        return doc_id

    def query(self, collection: str, filters: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        sql = "SELECT data FROM store WHERE collection=?"
        params: list[Any] = [collection]
        if filters and filters.get("run_id") is not None:
            sql += " AND run_id=?"
            params.append(str(filters["run_id"]))
        sql += " ORDER BY rowid"
        with closing(self._conn()) as conn:
            rows = conn.execute(sql, params).fetchall()
        docs = [json.loads(row[0]) for row in rows]
        if not filters:
            return docs
        return [doc for doc in docs if all(doc.get(key) == value for key, value in filters.items())]
