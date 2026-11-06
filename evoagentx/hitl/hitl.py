from __future__ import annotations

from ..core.base_config import BaseConfig


class HumanInTheLoop(BaseConfig):
    """人在回路：歧义澄清与关键动作审批。

    TODO(UNFINISHED): 评测时用自动批准实现，交互演示用 Console/GUI 实现。
    """

    enabled: bool = True

    def ask(self, question: str, options: list[str] | None = None, risk_level: str = "medium") -> str:
        if not self.enabled:
            return ""
        print(f"\n[HITL][{risk_level}] {question}")
        if options:
            for i, opt in enumerate(options, 1):
                print(f"  {i}. {opt}")
        return input("[HITL] 回复: ").strip()

