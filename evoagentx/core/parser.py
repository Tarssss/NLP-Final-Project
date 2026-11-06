from __future__ import annotations

from .base_config import BaseConfig


class Parser(BaseConfig):
    """LLM 输出解析器占位。

    TODO(UNFINISHED): 对齐 EvoAgentX 的 LLMOutputParser：str/json/xml/title/custom
    多种解析模式 + JSON schema 校验与自动修复。
    """

