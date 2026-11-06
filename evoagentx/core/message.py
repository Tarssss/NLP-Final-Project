from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import Field

from .base_config import BaseConfig
from .module_utils import generate_id, get_timestamp


class MessageType(str, Enum):
    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"
    TOOL = "tool"
    HUMAN = "human"


class Message(BaseConfig):
    """统一消息契约，所有通信都走 Message。"""

    role: MessageType = MessageType.USER
    content: str = ""
    sender: str = ""
    recipient: str | None = None
    recipients: list[str] = Field(default_factory=list)
    channel: str = "group"
    message_id: str = Field(default_factory=generate_id)
    parent_id: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)
    timestamp: str = Field(default_factory=get_timestamp)

    def to_llm_dict(self) -> dict[str, Any]:
        return {"role": self.role.value, "content": self.content}

