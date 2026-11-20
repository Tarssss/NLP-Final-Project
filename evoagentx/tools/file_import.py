"""显式跨工作区产物导入：把其他 Agent 工作区的文件复制进自己的工作区。

与 shared_read（只读）互补：审阅之后要"收编"上游正本（如 release 打包最终交付），
需要显式、有界、落自己目录的复制。写操作永远只发生在调用者自己的工作区内。
"""
from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any

from .tool import Tool
from .file_tool import sha256_of
from ..utils.workspace import AgentWorkspace

MAX_IMPORT_BYTES = 500_000


class FileImportTool(Tool):
    """从组内其他 Agent 工作区复制单个文件到自己的工作目录（含二进制，如截图）。"""

    name: str = "file_import"
    description: str = (
        "把其他 Agent 工作区中的文件复制到你自己的工作目录（用于打包自包含交付物）。"
        "agent 为源 Agent 名，path 为源文件相对其工作目录的路径，dest 为你目录内的目标路径。"
        "单文件上限 500KB；写操作只发生在你自己的目录。"
    )
    inputs: dict[str, dict[str, Any]] = {
        "agent": {"type": "string", "description": "源 Agent 名称"},
        "path": {"type": "string", "description": "源文件相对其工作目录的路径"},
        "dest": {"type": "string", "description": "复制到你工作目录内的目标路径"},
    }
    required: list[str] | None = ["agent", "path", "dest"]

    workspace: Path = Path("workspaces/default")
    workspaces_root: Path = Path("workspaces")

    def run(self, **kwargs: Any) -> Any:
        agent = kwargs["agent"]
        src_rel = kwargs["path"]
        dest_rel = kwargs["dest"]
        src_root = self.workspaces_root / agent
        if not src_root.is_dir():
            raise ValueError(f"不存在的工作区: {agent}")
        source = AgentWorkspace(root=src_root).resolve(src_rel)
        if not source.is_file():
            raise ValueError(f"源文件不存在: {agent}/{src_rel}")
        if source.stat().st_size > MAX_IMPORT_BYTES:
            raise ValueError(f"文件超出导入上限 {MAX_IMPORT_BYTES} 字节: {source.stat().st_size}")
        dest = AgentWorkspace(root=self.workspace).resolve(dest_rel)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, dest)
        return {"imported": f"{agent}/{src_rel}", "dest": str(dest),
                "bytes": source.stat().st_size, "sha256": sha256_of(dest)}
