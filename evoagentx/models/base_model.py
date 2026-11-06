from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from pydantic import Field

from ..core.base_config import BaseConfig


class LLMResponse(BaseConfig):
    content: str = ""
    tool_calls: list[dict[str, Any]] = Field(default_factory=list)
    # 各网关的 usage 可能带 prompt_tokens_details 等嵌套对象，因此用 Any。
    usage: dict[str, Any] = Field(default_factory=dict)
    raw: Any = None


class BaseLLM(ABC):
    """统一模型后端接口。

    本课程要求只用 DeepSeek 或 HKGAI，禁止 OpenAI/Anthropic；
    MockLLM 仅用于离线开发和 CI。
    """

    name: str = "base"

    @abstractmethod
    def generate(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
    ) -> LLMResponse:
        raise NotImplementedError

    def __call__(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
    ) -> LLMResponse:
        return self.generate(messages, tools)

