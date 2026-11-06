from __future__ import annotations

import json
from pathlib import Path

from pydantic import Field

from ..core.base_config import BaseConfig


class LongTermMemory(BaseConfig):
    """每个 Agent 的长期记忆（本地 JSONL）。

    TODO(UNFINISHED): 向量检索 + 结构化反思 + 版本化 skill/prompt 更新，
    并支持 memory on/off 消融。
    """

    storage_path: Path = Field(default=Path("memory_store.jsonl"))

    def add(self, record: dict) -> None:
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.storage_path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")

    def search(self, query: str, limit: int = 5) -> list[dict]:
        if not self.storage_path.exists():
            return []
        terms = [t for t in query.lower().split() if t]
        out: list[dict] = []
        with open(self.storage_path, "r", encoding="utf-8") as fh:
            for line in fh:
                try:
                    data = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if any(term in json.dumps(data, ensure_ascii=False).lower() for term in terms):
                    out.append(data)
                if len(out) >= limit:
                    break
        return out

