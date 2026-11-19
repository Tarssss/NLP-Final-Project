from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class StorageHandler(ABC):
    """统一存储接口：图 / 向量 / 关系库都实现它。"""

    @abstractmethod
    def save(self, collection: str, data: dict[str, Any]) -> str:
        raise NotImplementedError

    @abstractmethod
    def query(self, collection: str, filters: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        raise NotImplementedError

