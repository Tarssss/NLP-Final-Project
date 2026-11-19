from __future__ import annotations

from pathlib import Path

from pydantic import Field

from ..core.base_config import BaseConfig
from ..core.exception import WorkspaceViolation


class AgentWorkspace(BaseConfig):
    """File-tool boundary; this directory alone is not an OS security sandbox."""

    root: Path = Field(default=Path("workspaces/default"))

    def ensure(self) -> Path:
        self.root.mkdir(parents=True, exist_ok=True)
        return self.root

    def resolve(self, relative: str) -> Path:
        base = self.ensure().resolve()
        target = (base / relative).resolve()
        if not target.is_relative_to(base):
            raise WorkspaceViolation(f"越界访问: {relative}")
        return target

    def export_text(self, relative: str, destination: "AgentWorkspace", target: str) -> Path:
        """Explicit text artifact transfer; neither workspace gets unrestricted access."""
        return destination.write_text(target, self.read_text(relative))

    def write_text(self, relative: str, content: str) -> Path:
        target = self.resolve(relative)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        return target

    def read_text(self, relative: str) -> str:
        return self.resolve(relative).read_text(encoding="utf-8")

