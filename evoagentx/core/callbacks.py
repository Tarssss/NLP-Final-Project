from __future__ import annotations

from typing import Any, Callable


class CallbackManager:
    """回调占位：用于在关键节点记录 trace 或触发 HITL。

    TODO(UNFINISHED): 接 eval 的运行轨迹，自动统计完成率与耗时。
    """

    def __init__(self) -> None:
        self._handlers: list[Callable[[str, dict[str, Any]], None]] = []

    def register(self, handler: Callable[[str, dict[str, Any]], None]) -> None:
        self._handlers.append(handler)

    def emit(self, event: str, payload: dict[str, Any] | None = None) -> None:
        for handler in self._handlers:
            handler(event, payload or {})

