from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

from ...core.base_config import BaseConfig
from ..base import StorageHandler


class SQLiteStore(BaseConfig, StorageHandler):
    """轻量 SQLite 存储：存消息、经验、评测轨迹。

    TODO(UNFINISHED): 迁移/索引/并发写保护，按 run_id 分区。
    """

    db_path: Path = Path("evoagentx.db")

    def _conn(self) -> sqlite3.Connection:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(self.db_path)
        conn.execute(
            "CREATE TABLE IF NOT EXISTS store "
            "(id TEXT PRIMARY KEY, collection TEXT, data TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP)"
        )
        return conn

    def save(self, collection: str, data: dict[str, Any]) -> str:
        import uuid

        doc_id = data.get("id") or uuid.uuid4().hex[:16]
        conn = self._conn()
        conn.execute(
            "INSERT OR REPLACE INTO store(id, collection, data) VALUES(?,?,?)",
            (doc_id, collection, json.dumps(data, ensure_ascii=False)),
        )
        conn.commit()
        conn.close()
        return doc_id

    def query(self, collection: str, filters: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        conn = self._conn()
        rows = conn.execute("SELECT data FROM store WHERE collection=?", (collection,)).fetchall()
        conn.close()
        docs = [json.loads(r[0]) for r in rows]
        if not filters:
            return docs
        return [d for d in docs if all(d.get(k) == v for k, v in filters.items())]

