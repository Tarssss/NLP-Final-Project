from __future__ import annotations

from typing import Any

from .base_model import BaseLLM
from .mock_model import MockLLM


def get_llm(config: dict[str, Any]) -> BaseLLM:
    llm_type = config.get("llm_type", "MockLLM")
    if llm_type == "MockLLM":
        return MockLLM()
    if llm_type == "SessionMailbox":
        from .session_mailbox import SessionMailbox
        return SessionMailbox(config["directory"])
    if llm_type == "DeepSeekLLM":
        from .deepseek_model import DeepSeekLLM

        return DeepSeekLLM(
            base_url=config.get("base_url", "https://api.deepseek.com"),
            model=config.get("model", "deepseek-chat"),
            **{k: config[k] for k in ("api_key", "timeout", "max_retries", "temperature", "max_tokens") if k in config},
        )
    if llm_type == "HKGAILM":
        from .hkgai_model import HKGAILM

        return HKGAILM(
            base_url=config.get("base_url"),
            model=config.get("model"),
            api_key=config.get("api_key"),
            **{k: config[k] for k in ("timeout", "max_retries", "temperature", "max_tokens") if k in config},
        )
    raise ValueError(f"未知 llm_type: {llm_type}")

