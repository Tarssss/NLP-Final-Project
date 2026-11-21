"""Canonical artifact boundaries and checks over a single byte snapshot."""
from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Any

from ..core.exception import WorkspaceViolation


def resolve_agent_root(workspaces_root: Path, agent: str) -> Path:
    """Resolve only a named immediate workspace, never an arbitrary path/alias."""
    if not isinstance(agent, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", agent):
        raise WorkspaceViolation(f"越界或无效 Agent 名称: {agent!r}")
    base = workspaces_root.resolve()
    root = (base / agent).resolve()
    if root.parent != base or root.name != agent:
        raise WorkspaceViolation(f"越界工作区: {agent}")
    if not root.is_dir():
        raise ValueError(f"不存在的工作区: {agent}")
    return root


def read_snapshot(path: Path, limit: int | None = None) -> tuple[bytes, str]:
    """Hash the exact bytes returned, without reopening a mutable source."""
    with path.open("rb") as stream:
        content = stream.read() if limit is None else stream.read(limit + 1)
    if limit is not None and len(content) > limit:
        raise ValueError(f"文件超过导入上限 {limit} 字节")
    return content, hashlib.sha256(content).hexdigest()


def expected_digest(value: Any) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str) or not re.fullmatch(r"[0-9a-fA-F]{64}", value):
        raise ValueError("expected_sha256 必须为完整的 64 位十六进制 SHA-256")
    return value.lower()


def mismatch_result(agent: str, path: str, expected: str, actual: str) -> dict[str, Any]:
    """Keep failure machine-readable under Tool's returncode contract."""
    return {
        "returncode": 1,
        "error_code": "canonical_hash_mismatch",
        "output": "正本 SHA-256 与预期不符；未接受内容、未写入副本。请重读当前正本并重新审核后再导入。",
        "agent": agent, "path": path,
        "expected_sha256": expected, "actual_sha256": actual,
        "requires_reverification": True,
        "reread_call": {
            "tool": "shared_read",
            "arguments": {"mode": "read", "agent": agent, "path": path,
                          "expected_sha256": actual},
        },
    }
