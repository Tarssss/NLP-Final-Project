from __future__ import annotations

from ...core.base_config import BaseConfig


class VectorRetriever(BaseConfig):
    """TODO(UNFINISHED): 基于向量相似度检索文档。"""

    def retrieve(self, query: str, top_k: int = 5) -> list:
        raise NotImplementedError("UNFINISHED: VectorRetriever 尚未实现。")

