from __future__ import annotations

import os
from typing import Any

import httpx

from .base_model import BaseLLM, LLMResponse


class HKGAILM(BaseLLM):
    """HKGAI 后端（OpenAI 兼容 /chat/completions）。

    环境变量：HKGAI_API_KEY / HKGAI_BASE_URL / HKGAI_MODEL。
    """

    name = "HKGAILM"

    def __init__(
        self,
        base_url: str | None = None,
        model: str | None = None,
        api_key: str | None = None,
    ):
        self.base_url = (base_url or os.getenv("HKGAI_BASE_URL") or "https://api1.hkgai.net/v1").rstrip("/")
        self.model = model or os.getenv("HKGAI_MODEL") or "t2_hkgai-v3_fp8_1m_e7"
        self.api_key = api_key or os.getenv("HKGAI_API_KEY")
        if not self.api_key:
            raise ValueError("缺少 HKGAI_API_KEY，请在 .env 中配置")

    def generate(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
    ) -> LLMResponse:
        payload: dict[str, Any] = {"model": self.model, "messages": messages}
        if tools:
            payload["tools"] = tools
        resp = httpx.post(
            f"{self.base_url}/chat/completions",
            headers={"Authorization": f"Bearer {self.api_key}"},
            json=payload,
            timeout=120.0,
        )
        resp.raise_for_status()
        data = resp.json()
        message = data["choices"][0]["message"]
        return LLMResponse(
            content=message.get("content") or "",
            tool_calls=message.get("tool_calls") or [],
            usage=data.get("usage") or {},
            raw=data,
        )

