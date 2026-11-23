"""Explicit import of a verified canonical byte snapshot into the caller's workspace."""
from __future__ import annotations

import os
import tempfile
from pathlib import Path
from typing import Any

from pydantic import Field

from .tool import Tool
from .artifact_integrity import expected_digest, mismatch_result, read_snapshot, resolve_agent_root
from ..utils.workspace import AgentWorkspace

MAX_IMPORT_BYTES = 500_000


class FileImportTool(Tool):
    name: str = "file_import"
    description: str = (
        "把其他 Agent 的正本文件导入自己的工作区。传 expected_sha256 锁定已审核版本；"
        "哈希不匹配时不复制、不覆盖旧文件，返回失败及 shared_read 重读调用，须重审正本后重试。"
        "单文件上限 500KB，写入仅发生在自己的目录。"
    )
    inputs: dict[str, dict[str, Any]] = {
        "agent": {"type": "string", "description": "源 Agent 名称，不是路径"},
        "path": {"type": "string", "description": "源文件相对源工作区的路径"},
        "dest": {"type": "string", "description": "自己的工作区内的目标路径"},
        "expected_sha256": {"type": "string", "description": "可选，审核时记录的完整 64 位 SHA-256"},
    }
    required: list[str] | None = ["agent", "path", "dest"]
    workspace: Path = Path("workspaces/default")
    workspaces_root: Path = Path("workspaces")
    # 授权范围：非空清单 = 仅允许从清单内所有者导入；空 = 不限制（工具层默认宽松）。
    # 策略在 config 层强制：file_import 挂载时必须显式声明授权范围（file_import_grants）。
    allowed_owners: list[str] = Field(default_factory=list)

    def run(self, **kwargs: Any) -> Any:
        agent, src_rel, dest_rel = kwargs["agent"], kwargs["path"], kwargs["dest"]
        if self.allowed_owners and agent not in self.allowed_owners:
            raise ValueError(f"源 Agent 不在 file_import 授权范围内: {agent}"
                             f"（授权: {self.allowed_owners}）")
        expected = expected_digest(kwargs.get("expected_sha256"))
        src_root = resolve_agent_root(self.workspaces_root, agent)
        source = AgentWorkspace(root=src_root).resolve(src_rel)
        if not source.is_file():
            raise ValueError(f"源文件不存在: {agent}/{src_rel}")
        raw, digest = read_snapshot(source, MAX_IMPORT_BYTES)
        if expected is not None and expected != digest:
            result = mismatch_result(agent, src_rel, expected, digest)
            result.update(dest=dest_rel, imported=False, destination_unchanged=True)
            return result
        own_workspace = AgentWorkspace(root=self.workspace)
        dest = own_workspace.resolve(dest_rel)
        dest.parent.mkdir(parents=True, exist_ok=True)
        temporary: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(dir=dest.parent, prefix=".import-", delete=False) as stream:
                temporary = Path(stream.name)
                stream.write(raw)
                stream.flush()
                os.fsync(stream.fileno())
            if own_workspace.resolve(dest_rel) != dest:
                raise ValueError("目标路径在导入期间发生变化，未写入")
            os.replace(temporary, dest)
            temporary = None
            installed, installed_digest = read_snapshot(dest, MAX_IMPORT_BYTES)
            if installed_digest != digest or installed != raw:
                return {"returncode": 1, "error_code": "destination_changed",
                        "output": "目标副本在导入后发生变化，不能将其视为已验证交付物。",
                        "dest": str(dest), "expected_sha256": digest,
                        "actual_sha256": installed_digest, "imported": False}
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)
        return {"imported": f"{agent}/{src_rel}", "dest": str(dest), "bytes": len(raw),
                "sha256": digest, "source_sha256": digest,
                "hash_scope": "imported_snapshot_bytes", "verified_expected_hash": expected is not None}
