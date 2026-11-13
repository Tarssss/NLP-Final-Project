from __future__ import annotations

from collections import defaultdict
from pathlib import Path
from threading import RLock
from typing import Callable

from pydantic import Field, PrivateAttr

from ..core.base_config import BaseConfig
from ..core.message import Message, MessageType


class MessageBus(BaseConfig):
    """Thread-safe in-process messages with optional append-only JSONL audit."""

    history: list[Message] = Field(default_factory=list)
    subscribers: dict[str, list[Callable[[Message], None]]] = Field(default_factory=lambda: defaultdict(list))
    storage_path: Path | None = None
    _lock: RLock = PrivateAttr(default_factory=RLock)

    def subscribe(self, channel: str, handler: Callable[[Message], None]) -> None:
        with self._lock:
            handlers = self.subscribers.setdefault(channel, [])
            if handler not in handlers:
                handlers.append(handler)

    def unsubscribe(self, channel: str, handler: Callable[[Message], None]) -> None:
        with self._lock:
            handlers = self.subscribers.get(channel, [])
            if handler in handlers:
                handlers.remove(handler)

    def publish(self, message: Message) -> Message:
        with self._lock:
            if self.storage_path is not None:
                self.storage_path.parent.mkdir(parents=True, exist_ok=True)
                with self.storage_path.open("a", encoding="utf-8") as stream:
                    stream.write(message.model_dump_json() + "\n")
            self.history.append(message)
            for handler in tuple(self.subscribers.get(message.channel, [])):
                handler(message)
        return message

    def snapshot(self) -> list[Message]:
        with self._lock:
            return list(self.history)

    def direct(self, sender: str, recipient: str, content: str,
               role: MessageType = MessageType.ASSISTANT, session_id: str | None = None) -> Message:
        return self.publish(Message(sender=sender, recipient=recipient, recipients=[recipient],
            channel=f"dm:{recipient}", content=content, role=role,
            metadata={"session_id": session_id} if session_id else {}))

    def group(self, sender: str, participants: list[str], content: str,
              channel: str = "group", role: MessageType = MessageType.ASSISTANT) -> Message:
        return self.publish(Message(sender=sender, recipients=participants, channel=channel,
                                    content=content, role=role))
