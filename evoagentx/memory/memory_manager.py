from __future__ import annotations

from ..core.base_config import BaseConfig
from .long_term_memory import LongTermMemory
from .memory import ShortTermMemory


class MemoryManager(BaseConfig):
    """把短期记忆与长期记忆组合成一套检索接口。

    TODO(UNFINISHED): 任务开始时按目标检索长期记忆并注入上下文；
    任务结束后生成反思并写回。
    """

    short_term: ShortTermMemory = ShortTermMemory()
    long_term: LongTermMemory | None = None

    def retrieve(self, query: str, limit: int = 5) -> list[dict]:
        if self.long_term is None:
            return []
        return self.long_term.search(query, limit=limit)

