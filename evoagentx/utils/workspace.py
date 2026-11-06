from __future__ import annotations

from pathlib import Path

from pydantic import Field

from ..core.base_config import BaseConfig
from ..core.exception import WorkspaceViolation


class AgentWorkspace(BaseConfig):
    """每个 Agent 独立的本地工作目录（正式版应换成 Docker volume）。"""

    root: Path = Field(default=Path("workspaces/default"))

    def ensure(self) -> Path:
        self.root.mkdir(parents=True, exist_ok=True)
        return self.root

    def resolve(self, relative: str) -> Path:
        base = self.ensure().resolve()
        target = (base / relative).resolve()
        if not str(target).startswith(str(base)):
            raise WorkspaceViolation(f"越界访问: {relative}")
        return target

    def write_text(self, relative: str, content: str) -> Path:
        target = self.resolve(relative)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        return target

    def read_text(self, relative: str) -> str:
        return self.resolve(relative).read_text(encoding="utf-8")

