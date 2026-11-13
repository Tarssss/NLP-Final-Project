from __future__ import annotations

from ...core.base_config import BaseConfig


class Debate(BaseConfig):
    """Compatibility name for a deliberately excluded architecture option."""

    def run(self, topic: str, rounds: int = 3) -> list[str]:
        raise RuntimeError("Multi-Agent Debate is disabled by this project's architecture; use AgentManager task delegation.")

