from __future__ import annotations

from typing import Any


class Registry:
    """极简注册表：让模型、工具、动作、优化器按名字注册。"""

    def __init__(self) -> None:
        self._items: dict[str, Any] = {}

    def register(self, name: str, item: Any) -> None:
        self._items[name] = item

    def get(self, name: str) -> Any:
        if name not in self._items:
            raise KeyError(f"未注册: {name}")
        return self._items[name]

    def keys(self):
        return self._items.keys()


MODEL_REGISTRY = Registry()
TOOL_REGISTRY = Registry()
ACTION_REGISTRY = Registry()
OPTIMIZER_REGISTRY = Registry()

