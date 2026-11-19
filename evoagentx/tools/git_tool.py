from __future__ import annotations

import re
import os
import subprocess
from pathlib import Path
from typing import Any

from .tool import Tool
from ..utils.workspace import AgentWorkspace


class GitTool(Tool):
    """Restricted Git operations. The caller must apply approval_action before execution.

    No shell, arbitrary flags, force push, reset, clean or implicit staging. The
    configured workspace must itself be the repository root, not its ancestor.
    """

    name: str = "git"
    description: str = "Git status/diff/log/add/commit/push in the agent repository; commit and push require approval."
    inputs: dict[str, dict[str, Any]] = {
        "command": {"type": "string", "enum": ["status", "diff", "log", "add", "commit", "push"]},
        "paths": {"type": "array", "items": {"type": "string"}, "description": "Explicit relative paths for add"},
        "message": {"type": "string", "description": "Commit message"},
        "remote": {"type": "string", "description": "Configured remote name; default origin"},
        "branch": {"type": "string", "description": "Optional branch name"},
    }
    required: list[str] | None = ["command"]
    workspace: Path = Path("workspaces/default")
    timeout: float = 30

    def _git(self, args: list[str]) -> dict[str, Any]:
        proc = subprocess.run(["git", "-C", str(self.workspace.resolve()), *args],
                              capture_output=True, text=True, encoding="utf-8", errors="replace",
                              timeout=self.timeout, check=False,
                              creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
        output = proc.stdout + proc.stderr
        return {"returncode": proc.returncode, "output": output[:32768], "truncated": len(output) > 32768}

    def run(self, **kwargs: Any) -> Any:
        root = self.workspace.resolve()
        check = self._git(["rev-parse", "--show-toplevel"])
        if check["returncode"] != 0 or Path(check["output"].strip()).resolve() != root:
            raise ValueError("workspace must be the Git repository root; initialize it explicitly first")
        command = kwargs["command"]
        if command == "status":
            args = ["status", "--short"]
        elif command == "diff":
            args = ["diff", "--no-ext-diff", "--stat"]
        elif command == "log":
            args = ["log", "-10", "--oneline"]
        elif command == "add":
            paths = kwargs.get("paths", [])
            if not isinstance(paths, list) or not paths:
                raise ValueError("add requires explicit paths")
            safe = []
            for path in paths:
                target = AgentWorkspace(root=root).resolve(path)
                if target == root or ".git" in target.relative_to(root).parts:
                    raise ValueError("Stage individual artifacts, not the root or Git metadata")
                safe.append(str(target.relative_to(root)))
            args = ["--literal-pathspecs", "add", "--", *safe]
        elif command == "commit":
            message = str(kwargs.get("message", "")).strip()
            if not message:
                raise ValueError("commit requires a message")
            args = ["commit", "-m", message]
        elif command == "push":
            remote = str(kwargs.get("remote", "origin"))
            branch = str(kwargs.get("branch", ""))
            if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", remote):
                raise ValueError("remote must be a configured remote name, not a URL or option")
            if branch and (branch.startswith("-") or not re.fullmatch(r"[A-Za-z0-9_./-]+", branch)):
                raise ValueError("invalid branch")
            args = ["push", remote] + ([branch] if branch else [])
        else:
            raise ValueError(f"Unsupported git command: {command}")
        return self._git(args)
