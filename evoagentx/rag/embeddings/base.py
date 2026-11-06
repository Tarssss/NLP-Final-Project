from __future__ import annotations

from abc import abstractmethod

from ...core.base_config import BaseConfig


class BaseEmbedding(BaseConfig):
    """TODO(UNFINISHED): 嵌入模型抽象。"""

    @abstractmethod
    def embed(self, text: str) -> list[float]:
        raise NotImplementedError

