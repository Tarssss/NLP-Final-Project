from __future__ import annotations

import json
import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path

from evoagentx.storages import SQLiteStore


class SQLiteStoreTest(unittest.TestCase):
    def test_collection_scoping_run_filter_and_concurrent_writes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = SQLiteStore(db_path=Path(tmp) / "records.db")
            store.save("agent-a", {"id": "same", "run_id": "run-1", "value": "A"})
            store.save("agent-b", {"id": "same", "run_id": "run-2", "value": "B"})
            with ThreadPoolExecutor(max_workers=3) as pool:
                list(pool.map(lambda i: store.save("traces", {"id": str(i), "run_id": "run-1"}), range(8)))
            self.assertEqual(store.query("agent-a")[0]["value"], "A")
            self.assertEqual(store.query("agent-b")[0]["value"], "B")
            self.assertEqual(len(store.query("traces", {"run_id": "run-1"})), 8)
            self.assertEqual(store.query("traces", {"run_id": "run-2"}), [])

    def test_legacy_primary_key_migrates_without_losing_data(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "old.db"
            with closing(sqlite3.connect(db_path)) as conn, conn:
                conn.execute("CREATE TABLE store (id TEXT PRIMARY KEY, collection TEXT, data TEXT, created_at TEXT)")
                conn.execute("INSERT INTO store VALUES(?,?,?,?)", (
                    "same", "agent-a", json.dumps({"id": "same", "run_id": "old", "value": 42}), "2020-01-01",
                ))
            store = SQLiteStore(db_path=db_path)
            store.save("agent-b", {"id": "same", "value": 43})
            self.assertEqual(store.query("agent-a", {"run_id": "old"})[0]["value"], 42)
            self.assertEqual(store.query("agent-b")[0]["value"], 43)
            with closing(sqlite3.connect(db_path)) as conn:
                self.assertEqual(conn.execute("SELECT created_at FROM store WHERE collection='agent-a'").fetchone()[0], "2020-01-01")


if __name__ == "__main__":
    unittest.main()
