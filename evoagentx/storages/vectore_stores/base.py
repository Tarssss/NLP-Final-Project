from __future__ import annotations

from abc import abstractmethod
from typing import Any

from ...core.base_config import BaseConfig


class VectorStore(BaseConfig):
    """TODO(UNFINISHED): 向量库抽象。第一版可用 numpy 余弦相似度，
    后续接 FAISS / Chroma / Qdrant。"""

    @abstractmethod
    def add(self, vectors: list[list[float]], ids: list[str], metadata: list[dict[str, Any]] | None = None) -> None:
        raise NotImplementedError

    @abstractmethod
    def search(self, query: list[float], top_k: int = 5) -> list[dict[str, Any]]:
        raise NotImplementedError

