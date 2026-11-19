from __future__ import annotations

from pydantic import Field
from ..core.base_config import BaseConfig


class HumanInTheLoop(BaseConfig):
    """Console approval, or explicit scripted responses for reproducible tests.

    Disabled/noninteractive input denies; there is no implicit auto-approval.
    """

    enabled: bool = True
    responses: list[str] = Field(default_factory=list)

    def ask(self, question: str, options: list[str] | None = None, risk_level: str = "medium") -> str:
        if not self.enabled:
            return ""
        if self.responses:
            answer = self.responses.pop(0)
        else:
            print(f"\n[HITL][{risk_level}] {question}")
            for i, option in enumerate(options or [], 1):
                print(f"  {i}. {option}")
            try:
                answer = input("[HITL] Reply: ").strip()
            except (EOFError, OSError):
                return ""
        if options and answer.isdigit() and 1 <= int(answer) <= len(options):
            return options[int(answer) - 1]
        return answer.strip()
