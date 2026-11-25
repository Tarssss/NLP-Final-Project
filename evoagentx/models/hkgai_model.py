from __future__ import annotations

import os
import time
from typing import Any

import httpx

from .base_model import BaseLLM, LLMResponse

MAX_OUTPUT_CEILING = 65536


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
        timeout: float = 120.0,
        max_retries: int = 2,
        temperature: float = 0.0,
        max_tokens: int = 2048,
    ):
        self.base_url = (base_url or os.getenv("HKGAI_BASE_URL") or "https://api1.hkgai.net/v1").rstrip("/")
        self.model = model or os.getenv("HKGAI_MODEL") or "t2_hkgai-v3_fp8_1m_e7"
        self.api_key = api_key or os.getenv("HKGAI_API_KEY")
        if not self.api_key:
            raise ValueError("缺少 HKGAI_API_KEY，请在 .env 中配置")
        if timeout <= 0 or not 0 <= max_retries <= 5:
            raise ValueError("timeout must be positive and max_retries must be between 0 and 5")
        self.timeout, self.max_retries = timeout, max_retries
        self.temperature, self.max_tokens = temperature, max_tokens

    def generate(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
    ) -> LLMResponse:
        payload: dict[str, Any] = {"model": self.model, "messages": messages,
                                   "temperature": self.temperature, "max_tokens": self.max_tokens}
        if tools:
            payload["tools"] = tools
        # 推理模型的长上下文任务可能把输出预算全部耗于 reasoning，正文被截断为空
        # （finish_reason=length，实测多次"Agent 未返回有效输出"均源于此）。
        # 检测到 length 截断时加倍预算重试，有界上限 MAX_OUTPUT_CEILING。
        budget = self.max_tokens
        while True:
            payload["max_tokens"] = budget
            for attempt in range(self.max_retries + 1):
                try:
                    resp = httpx.post(
                        f"{self.base_url}/chat/completions",
                        headers={"Authorization": f"Bearer {self.api_key}"},
                        json=payload, timeout=self.timeout,
                    )
                    if resp.status_code in {429, 500, 502, 503, 504} and attempt < self.max_retries:
                        # 网关过载（502/503/504）恢复常需数十秒——退避上限提高到 25s
                        # （实测教训：8s 上限在长文生成的高负载期不够，504 会击穿重试预算）。
                        time.sleep(min(5 * (attempt + 1), 25))
                        continue
                    resp.raise_for_status()
                    break
                except (httpx.TimeoutException, httpx.TransportError):
                    if attempt == self.max_retries:
                        raise
                    time.sleep(min(2 ** attempt, 8))
            data = resp.json()
            finish_reason = (data.get("choices") or [{}])[0].get("finish_reason")
            if finish_reason == "length" and budget < MAX_OUTPUT_CEILING:
                budget = min(budget * 2, MAX_OUTPUT_CEILING)
                continue
            break
        message = data["choices"][0]["message"]
        return LLMResponse(
            content=message.get("content") or "",
            tool_calls=message.get("tool_calls") or [],
            usage=data.get("usage") or {},
            raw=data,
        )

