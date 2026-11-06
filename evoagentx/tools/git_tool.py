from __future__ import annotations

from typing import Any

from .tool import Tool


class GitTool(Tool):
    """Git 提交与推送。

    TODO(UNFINISHED): commit 前必须经过 HITL 审批；push 属于关键动作，
    默认拒绝，仅在人类确认后执行。
    """

    name: str = "git"
    description: str = "在 workspace 内执行 git 操作。"
    inputs: dict[str, dict[str, Any]] = {
        "command": {"type": "string", "description": "git 子命令"},
    }
    required: list[str] | None = ["command"]

    def run(self, **kwargs: Any) -> Any:
        raise NotImplementedError("UNFINISHED: GitTool 尚未实现，且需接入 HITL。")

