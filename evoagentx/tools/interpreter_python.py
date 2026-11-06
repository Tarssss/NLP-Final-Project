from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any

from .tool import Tool


class PythonInterpreter(Tool):
    """在 workspace 内执行 Python 代码片段。

    TODO(UNFINISHED): 当前是 subprocess 弱隔离，正式版必须放到每个 Agent
    自己的 Docker 容器里，并限制 CPU/内存/网络。
    """

    name: str = "python_interpreter"
    description: str = "执行 Python 代码并返回 stdout/stderr。"
    inputs: dict[str, dict[str, Any]] = {
        "code": {"type": "string", "description": "Python 代码"},
        "timeout": {"type": "number", "description": "超时秒数"},
    }
    required: list[str] | None = ["code"]

    workspace: Path = Path("workspaces/default")

    def run(self, **kwargs: Any) -> Any:
        code = kwargs["code"]
        timeout = float(kwargs.get("timeout", 10))
        proc = subprocess.run(
            ["python3", "-c", code],
            cwd=self.workspace,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        return {"returncode": proc.returncode, "output": proc.stdout + proc.stderr}

