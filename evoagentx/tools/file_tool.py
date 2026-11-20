from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

from .tool import Tool
from ..utils.workspace import AgentWorkspace


def sha256_of(path: Path) -> str:
    """文件 SHA-256（正本校验用）；工具级自动计算，不依赖模型自觉。"""
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


class FileTool(Tool):
    """在 Agent 自己的 workspace 内读写文本文件。

    文档输出限制为纯文本；明确拒绝 PDF/Word/PPT 等专有格式。
    """

    name: str = "file_tool"
    description: str = "读取、生成、更新、追加或删除 Agent 私有 workspace 内的文件。"
    inputs: dict[str, dict[str, Any]] = {
        "path": {"type": "string", "description": "相对 workspace 的路径"},
        "content": {"type": "string", "description": "写入内容；读取时可为空"},
        "mode": {"type": "string", "enum": ["read", "write", "append", "update", "delete"]},
        "old": {"type": "string", "description": "update: nonempty text to replace"},
        "new": {"type": "string", "description": "update: replacement text"},
    }
    required: list[str] | None = ["path", "mode"]

    workspace: Path = Path("workspaces/default")

    def run(self, **kwargs: Any) -> Any:
        path = kwargs["path"]
        mode = kwargs.get("mode", "read")
        target = AgentWorkspace(root=self.workspace).resolve(path)
        forbidden = {".pdf", ".doc", ".docx", ".ppt", ".pptx"}
        if target.suffix.lower() in forbidden:
            raise ValueError(f"课程禁止处理专有文档格式: {target.suffix}")
        if mode == "write":
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(kwargs.get("content", ""), encoding="utf-8")
            return {"path": str(target), "sha256": sha256_of(target)}
        if mode == "append":
            target.parent.mkdir(parents=True, exist_ok=True)
            with open(target, "a", encoding="utf-8") as fh:
                fh.write(kwargs.get("content", ""))
            return {"path": str(target), "sha256": sha256_of(target)}
        if mode == "update":
            old = kwargs.get("old", "")
            new = kwargs.get("new", "")
            if not old:
                raise ValueError("update requires nonempty 'old'")
            content = target.read_text(encoding="utf-8")
            if old not in content:
                raise ValueError("Text to replace was not found")
            target.write_text(content.replace(old, new), encoding="utf-8")
            return {"path": str(target), "sha256": sha256_of(target)}
        if mode == "delete":
            if target.exists():
                target.unlink()
            return str(target)
        if mode == "read":
            return target.read_text(encoding="utf-8")
        raise ValueError(f"未知文件模式: {mode}")

