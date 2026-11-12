from __future__ import annotations

from typing import Any, Callable


class CallbackManager:
    """Invoke registered event handlers synchronously, in registration order.

    Handler exceptions propagate to the caller. Evaluation metrics are computed
    by the benchmark runner, rather than implicitly by these optional hooks.
    """

    def __init__(self) -> None:
        self._handlers: list[Callable[[str, dict[str, Any]], None]] = []

    def register(self, handler: Callable[[str, dict[str, Any]], None]) -> None:
        self._handlers.append(handler)

    def emit(self, event: str, payload: dict[str, Any] | None = None) -> None:
        for handler in self._handlers:
            handler(event, payload or {})

