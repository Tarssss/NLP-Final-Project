from __future__ import annotations

from collections import defaultdict
from typing import Callable

from ..core.base_config import BaseConfig
from ..core.message import Message, MessageType


class MessageBus(BaseConfig):
    """进程内消息总线，支撑 1-on-1 私聊、群聊和 HITL 通知。

    后续可替换为 SQLite/WebSocket/Telegram 实现；接口保持 publish/subscribe。
    """

    history: list[Message] = []
    subscribers: dict[str, list[Callable[[Message], None]]] = defaultdict(list)

    def subscribe(self, channel: str, handler: Callable[[Message], None]) -> None:
        self.subscribers[channel].append(handler)

    def publish(self, message: Message) -> Message:
        self.history.append(message)
        for handler in self.subscribers.get(message.channel, []):
            handler(message)
        return message

    def direct(
        self,
        sender: str,
        recipient: str,
        content: str,
        role: MessageType = MessageType.ASSISTANT,
    ) -> Message:
        return self.publish(
            Message(
                sender=sender,
                recipient=recipient,
                recipients=[recipient],
                channel=f"dm:{recipient}",
                content=content,
                role=role,
            )
        )

    def group(
        self,
        sender: str,
        participants: list[str],
        content: str,
        channel: str = "group",
        role: MessageType = MessageType.ASSISTANT,
    ) -> Message:
        return self.publish(
            Message(
                sender=sender,
                recipients=participants,
                channel=channel,
                content=content,
                role=role,
            )
        )

