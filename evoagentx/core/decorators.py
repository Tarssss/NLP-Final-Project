from __future__ import annotations

from functools import wraps
from typing import Any, Callable


def optional_async(func: Callable[..., Any]) -> Callable[..., Any]:
    """Preserve the wrapped callable's return behavior.

    A coroutine function still returns a coroutine that the caller must await;
    this compatibility wrapper does not create an event loop or run work async.
    """

    @wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        return func(*args, **kwargs)

    return wrapper

