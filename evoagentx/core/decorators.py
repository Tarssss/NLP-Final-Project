from __future__ import annotations

from functools import wraps
from typing import Any, Callable


def optional_async(func: Callable[..., Any]) -> Callable[..., Any]:
    """占位装饰器：兼容同步/异步执行。

    TODO(UNFINISHED): 对齐 EvoAgentX 的 call_maybe_async。
    """

    @wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        return func(*args, **kwargs)

    return wrapper

