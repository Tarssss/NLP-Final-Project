from __future__ import annotations

from typing import Any


def remove_none(data: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in data.items() if v is not None}


def add_llm_config_to_agent_dict(agents: list[dict], llm_config: dict) -> list[dict]:
    out = []
    for agent in agents:
        merged = dict(agent)
        merged.setdefault("llm_config", llm_config)
        out.append(merged)
    return out

