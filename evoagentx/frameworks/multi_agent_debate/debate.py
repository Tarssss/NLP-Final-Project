from __future__ import annotations

from ...core.base_config import BaseConfig


class Debate(BaseConfig):
    """TODO(UNFINISHED): 多 Agent 辩论框架（多轮发言、收敛、剪枝）。"""

    def run(self, topic: str, rounds: int = 3) -> list[str]:
        raise NotImplementedError("UNFINISHED: Debate 尚未实现。")

