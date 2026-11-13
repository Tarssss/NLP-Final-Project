from __future__ import annotations

from pydantic import Field

from ..core.base_config import BaseConfig
from ..core.message import Message, MessageType
from ..core.module_utils import generate_id
from .bus import MessageBus


class ChatSession(BaseConfig):
    """人 + 多 Agent 的群聊；也支持人-Agent 私聊消息。"""

    session_id: str = Field(default_factory=generate_id)
    participants: list[str] = Field(default_factory=list)
    bus: MessageBus = Field(default_factory=MessageBus)

    @property
    def channel(self) -> str:
        return f"group:{self.session_id}"

    def human_message(self, content: str) -> Message:
        return self.bus.group("human", self.participants, content, self.channel, MessageType.HUMAN)

    def agent_message(self, sender: str, content: str) -> Message:
        return self.bus.group(sender, self.participants, content, self.channel)

    def direct_message(
        self,
        sender: str,
        recipient: str,
        content: str,
        role: MessageType = MessageType.ASSISTANT,
    ) -> Message:
        return self.bus.direct(sender, recipient, content, role, session_id=self.session_id)

    def transcript(self) -> list[dict]:
        prefix = self.channel
        direct = {f"dm:{p}" for p in self.participants}
        return [
            m.model_dump(mode="json")
            for m in self.bus.snapshot()
            if m.channel == prefix or (
                m.channel in direct and m.metadata.get("session_id") == self.session_id
            )
        ]

