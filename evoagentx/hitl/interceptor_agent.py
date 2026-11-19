from __future__ import annotations

from typing import Any
from ..agents.agent import Agent
from ..tools.tool import Tool
from .approval_manager import ApprovalManager


class InterceptorAgent(Agent):
    """Reusable approval adapter for tools outside an ActionAgent loop."""

    def approve(self, tool: Tool, args: dict[str, Any]) -> bool:
        policy = self.approval_manager or ApprovalManager()
        action = tool.approval_action(args)
        if not policy.require_approval(action):
            return True
        answer = "" if self.hitl is None else self.hitl.ask(
            f"{self.name}: approve {action}?", ["approve", "deny"], policy.risk_level(action))
        approved = answer.lower() in {"approve", "yes", "y", "??"}
        policy.record(action, approved, self.name, {"arguments": args})
        return approved
