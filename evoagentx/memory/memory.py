from __future__ import annotations

from pydantic import Field

from ..core.message import Message
from ..core.module import BaseModule


class BaseMemory(BaseModule):
    messages: list[Message] = Field(default_factory=list)
    capacity: int | None = None

    def add(self, message: Message) -> None:
        self.messages.append(message)
        if self.capacity and len(self.messages) > self.capacity:
            self.messages = self.messages[-self.capacity :]

    def clear(self) -> None:
        self.messages.clear()

    def last_n(self, n: int) -> list[Message]:
        return self.messages[-n:] if n else self.messages


class ShortTermMemory(BaseMemory):
    """单次 workflow 内的短期上下文。"""

