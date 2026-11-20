"""只读共享审阅工具：让 Agent 能读取组内其他 Agent 工作区的文件正本。

写权限仍严格隔离（file_tool 只作用于自己目录）；本工具只提供 list/read，
用于核查、评审、测试等需要读取上游交付物正文的场景——否则验证只能基于交接摘要，
无法闭合（实测教训见 results/midtest-final/judge_results.json）。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from .tool import Tool
from .file_tool import sha256_of
from ..utils.workspace import AgentWorkspace

READ_CHAR_LIMIT = 60000


class SharedReadTool(Tool):
    """跨工作区只读：list 列出组内文件清单，read 读取指定文件正文。"""

    name: str = "shared_read"
    description: str = (
        "只读审阅组内其他 Agent 工作区的文件。核查/评审/测试任务必须用它读取上游交付的"
        "文件正本，不得仅凭交接摘要下结论。list 列出文件清单，read 读取正文。不能写入。"
    )
    inputs: dict[str, dict[str, Any]] = {
        "mode": {"type": "string", "enum": ["list", "read"],
                 "description": "list: 列出文件清单（可省略 agent 列出全部）；read: 读取指定文件正文"},
        "agent": {"type": "string", "description": "目标 Agent 名称（read 必填；list 可选）"},
        "path": {"type": "string", "description": "目标文件相对该 Agent 工作区的路径（read 必填）"},
    }
    required: list[str] | None = ["mode"]

    workspaces_root: Path = Path("workspaces")

    def run(self, **kwargs: Any) -> Any:
        mode = kwargs.get("mode", "list")
        if mode == "list":
            return self._list(kwargs.get("agent"))
        if mode == "read":
            agent = kwargs.get("agent", "")
            path = kwargs.get("path", "")
            if not agent or not path:
                raise ValueError("read 模式需要 agent 与 path")
            return self._read(agent, path)
        raise ValueError(f"未知模式: {mode}（只支持 list/read，无写入）")

    def _list(self, agent: str | None) -> dict[str, Any]:
        listing: dict[str, list[str]] = {}
        root = self.workspaces_root
        if not root.is_dir():
            return {"agents": listing, "note": "尚无任何工作区"}
        targets = sorted([agent] if agent else [p.name for p in root.iterdir() if p.is_dir()])
        unknown = [name for name in targets if not (root / name).is_dir()]
        if unknown:
            raise ValueError(f"不存在的工作区: {unknown}")
        for name in targets:
            files = sorted(str(p.relative_to(root / name)) for p in (root / name).rglob("*")
                           if p.is_file() and "__pycache__" not in p.parts)
            listing[name] = files
        return {"agents": listing}

    def _read(self, agent: str, relative: str) -> dict[str, Any]:
        root = self.workspaces_root / agent
        if not root.is_dir():
            raise ValueError(f"不存在的工作区: {agent}")
        # 复用 AgentWorkspace.resolve 做越界防护（只读，不做写操作）。
        target = AgentWorkspace(root=root).resolve(relative)
        if not target.is_file():
            raise ValueError(f"文件不存在: {agent}/{relative}")
        text = target.read_text(encoding="utf-8", errors="replace")
        note = "" if len(text) <= READ_CHAR_LIMIT else (
            f"（截断：原文 {len(text)} 字符，仅返回前 {READ_CHAR_LIMIT}）")
        return {"agent": agent, "path": relative, "chars": len(text),
                "sha256": sha256_of(target),
                "content": text[:READ_CHAR_LIMIT], "note": note}
