from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Any
from pydantic import Field, PrivateAttr
from ..core.base_config import BaseConfig
from ..rag.retrievers.vector_retriever import VectorRetriever
from ..rag.schema import Document


class LongTermMemory(BaseConfig):
    """Per-agent JSONL memory ranked by TF-IDF cosine similarity.

    This is lexical vector retrieval, not a pretrained semantic embedding. A
    malformed record is reported with its line number rather than silently used.
    """

    storage_path: Path = Field(default=Path("memory_store.jsonl"))
    _lock: Any = PrivateAttr(default_factory=threading.RLock)
    _index: VectorRetriever = PrivateAttr(default_factory=VectorRetriever)
    _signature: tuple[int, int] | None = PrivateAttr(default=None)
    _indexed_records: list[dict] = PrivateAttr(default_factory=list)

    def add(self, record: dict) -> None:
        serialized = json.dumps(record, ensure_ascii=False, allow_nan=False)
        with self._lock:
            self.storage_path.parent.mkdir(parents=True, exist_ok=True)
            with self.storage_path.open("a", encoding="utf-8") as fh:
                fh.write(serialized + "\n")
            self._signature = None

    def records(self) -> list[dict]:
        with self._lock:
            if not self.storage_path.exists():
                return []
            out = []
            with self.storage_path.open(encoding="utf-8") as fh:
                for number, line in enumerate(fh, 1):
                    if not line.strip():
                        continue
                    try:
                        record = json.loads(line)
                    except json.JSONDecodeError as exc:
                        raise ValueError(f"Malformed memory JSON at line {number}: {self.storage_path}") from exc
                    if not isinstance(record, dict):
                        raise ValueError(f"Memory line {number} must contain an object")
                    out.append(record)
            return out

    @staticmethod
    def _search_text(record: dict) -> str:
        fields = ("task", "output", "lesson", "lessons", "failure_reason", "summary")
        parts = [str(record[key]) for key in fields if record.get(key)]
        return "\n".join(parts)[:12000] or json.dumps(record, ensure_ascii=False)

    def search(self, query: str, limit: int = 5) -> list[dict]:
        if not query.strip() or limit <= 0:
            return []
        with self._lock:
            if not self.storage_path.exists():
                return []
            stat = self.storage_path.stat()
            signature = (stat.st_mtime_ns, stat.st_size)
            if signature != self._signature:
                self._indexed_records = self.records()
                docs = [Document(id=str(i), text=self._search_text(record))
                        for i, record in enumerate(self._indexed_records)]
                self._index.index(docs)
                self._signature = signature
            return [
                {**self._indexed_records[int(hit["id"])], "retrieval_score": hit["score"]}
                for hit in self._index.retrieve(query, top_k=limit)
            ]
