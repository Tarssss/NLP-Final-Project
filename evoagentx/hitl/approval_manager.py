from __future__ import annotations

from ..core.base_config import BaseConfig


class ApprovalManager(BaseConfig):
    """关键动作审批门：读操作放行，写/删除/推送等要求人类确认。"""

    def require_approval(self, action: str) -> bool:
        normalized = action.lower().replace("_", ".")
        return (
            normalized in {"git", "git.push", "file.delete", "file.remove", "execute.untrusted"}
            or normalized.endswith(".delete")
            or normalized.endswith(".remove")
        )

