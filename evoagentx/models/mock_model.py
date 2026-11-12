from __future__ import annotations

from typing import Any

from .base_model import BaseLLM, LLMResponse


class MockLLM(BaseLLM):
    """离线 Mock，输出确定、不产生真实调用，用于跑通管线和 CI。"""

    name = "MockLLM"

    def generate(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
    ) -> LLMResponse:
        last_user = next(
            (m["content"] for m in reversed(messages) if m.get("role") == "user"),
            "",
        )
        return LLMResponse(content=f"[mock] received: {last_user}")

