from __future__ import annotations

from typing import Any

from pydantic import Field

from ..core.base_config import BaseConfig


class LLMConfig(BaseConfig):
    llm_type: str
    model: str
    temperature: float | None = None
    max_tokens: int | None = None
    tools: list[Any] | None = None


class MockLLMConfig(LLMConfig):
    llm_type: str = "MockLLM"


class DeepSeekLLMConfig(LLMConfig):
    """DeepSeek Chat Completions 配置。"""

    llm_type: str = "DeepSeekLLM"
    api_key: str | None = None
    base_url: str = "https://api.deepseek.com"


class HKGAIConfig(LLMConfig):
    """HKGAI 配置（OpenAI 兼容网关）。"""

    llm_type: str = "HKGAILM"
    api_key: str | None = None
    base_url: str = "https://api1.hkgai.net/v1"

