from __future__ import annotations

from typing import Any

from .base_model import BaseLLM, LLMResponse


class DeepSeekLLM(BaseLLM):
    """DeepSeek 后端。

    TODO(UNFINISHED): 用 httpx 调用 {base_url}/chat/completions，
    实现超时、重试、限流、token 统计、tools 参数与结构化输出。
    API key 从 DEEPSEEK_API_KEY 读取。
    """

    name = "DeepSeekLLM"

    def __init__(self, base_url: str = "https://api.deepseek.com", model: str = "deepseek-chat"):
        self.base_url = base_url.rstrip("/")
        self.model = model

    def generate(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
    ) -> LLMResponse:
        raise NotImplementedError("UNFINISHED: DeepSeekLLM 尚未实现，请先使用 MockLLM。")

