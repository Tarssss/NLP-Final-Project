"""Read canonical files in explicitly named peer workspaces without write access."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from pydantic import Field

from .tool import Tool
from .artifact_integrity import expected_digest, mismatch_result, read_snapshot, resolve_agent_root
from ..core.exception import WorkspaceViolation
from ..utils.workspace import AgentWorkspace

READ_CHAR_LIMIT = 60000


class SharedReadTool(Tool):
    name: str = "shared_read"
    description: str = (
        "只读审阅组内其他 Agent 的文件正本。list 列出文件；read 读取正文及同一字节快照的 SHA-256。"
        "复验时传 expected_sha256 完整哈希；不匹配会失败并返回明确重读调用，不得继续使用旧副本。"
    )
    inputs: dict[str, dict[str, Any]] = {
        "mode": {"type": "string", "enum": ["list", "read"]},
        "agent": {"type": "string", "description": "Agent 名称，不是路径；read 必填"},
        "path": {"type": "string", "description": "相对目标 Agent 工作区的文件路径"},
        "expected_sha256": {"type": "string", "description": "可选，审核时记录的完整 64 位 SHA-256"},
    }
    required: list[str] | None = ["mode"]
    workspaces_root: Path = Path("workspaces")
    # 授权范围：非空清单 = 仅允许读取清单内所有者；空 = 不限制（工具层默认宽松）。
    # 策略在 config 层强制：shared_read 挂载时必须显式声明授权范围（shared_read_grants）。
    allowed_owners: list[str] = Field(default_factory=list)

    def _authorize(self, agent: str) -> str:
        if self.allowed_owners and agent not in self.allowed_owners:
            raise ValueError(f"源 Agent 不在 shared_read 授权范围内: {agent}"
                             f"（授权: {self.allowed_owners}）")
        return agent

    def run(self, **kwargs: Any) -> Any:
        mode = kwargs.get("mode", "list")
        if mode == "list":
            if kwargs.get("expected_sha256") is not None:
                raise ValueError("expected_sha256 仅用于 read 模式")
            return self._list(kwargs.get("agent"))
        if mode == "read":
            agent, path = kwargs.get("agent", ""), kwargs.get("path", "")
            if not agent or not path:
                raise ValueError("read 模式需要 agent 与 path")
            return self._read(self._authorize(agent), path,
                              expected_digest(kwargs.get("expected_sha256")))
        raise ValueError(f"未知模式: {mode}（仅支持 list/read，无写入）")

    def _list(self, agent: str | None) -> dict[str, Any]:
        listing: dict[str, list[str]] = {}
        root = self.workspaces_root.resolve()
        if not root.is_dir() and agent is None:
            return {"agents": listing, "note": "尚无任何工作区"}
        if agent is not None:
            targets = [(agent, resolve_agent_root(root, self._authorize(agent)))]
        else:
            if self.allowed_owners:
                names = sorted(self.allowed_owners)
            else:
                names = [c.name for c in sorted(root.iterdir()) if c.is_dir()]
            targets = []
            for name in names:
                if not (root / name).is_dir():
                    continue
                try:
                    targets.append((name, resolve_agent_root(root, name)))
                except WorkspaceViolation:
                    continue  # 符号链接/越界工作区不列入清单
        for name, source_root in targets:
            listing[name] = sorted(
                p.relative_to(source_root).as_posix() for p in source_root.rglob("*")
                if p.is_file() and "__pycache__" not in p.parts
                and p.resolve().is_relative_to(source_root)
            )
        return {"agents": listing}

    def _read(self, agent: str, relative: str, expected: str | None = None) -> dict[str, Any]:
        root = resolve_agent_root(self.workspaces_root, agent)
        target = AgentWorkspace(root=root).resolve(relative)
        if not target.is_file():
            raise ValueError(f"文件不存在: {agent}/{relative}")
        raw, digest = read_snapshot(target)
        if expected is not None and expected != digest:
            return mismatch_result(agent, relative, expected, digest)
        text = raw.decode("utf-8", errors="replace")
        truncated = len(text) > READ_CHAR_LIMIT
        return {"agent": agent, "path": relative, "chars": len(text), "bytes": len(raw),
                "sha256": digest, "hash_scope": "complete_file_bytes",
                "content": text[:READ_CHAR_LIMIT], "truncated": truncated,
                "note": f"（截断：原文 {len(text)} 字符，仅返回前 {READ_CHAR_LIMIT}）" if truncated else ""}
