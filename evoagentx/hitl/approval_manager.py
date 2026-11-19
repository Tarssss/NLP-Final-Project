from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock
from typing import Any

from pydantic import PrivateAttr
from ..core.base_config import BaseConfig


class ApprovalManager(BaseConfig):
    """Conservative approval policy and append-only decision audit."""

    audit_path: Path | None = None
    _lock: Any = PrivateAttr(default_factory=Lock)

    def risk_level(self, action: str) -> str:
        normalized = action.lower().replace("_", ".")
        if normalized in {"git", "git.commit", "git.push", "execute.untrusted"} or normalized.endswith((".delete", ".remove")):
            return "high"
        if normalized.endswith((".write", ".append", ".update", ".add")) or normalized == "python.interpreter":
            return "medium"
        return "low"

    def require_approval(self, action: str) -> bool:
        return self.risk_level(action) == "high"

    def record(self, action: str, approved: bool, agent: str = "", details: dict[str, Any] | None = None) -> dict[str, Any]:
        entry = {"timestamp": datetime.now(timezone.utc).isoformat(), "agent": agent,
                 "action": action, "risk_level": self.risk_level(action), "approved": approved,
                 "details": details or {}}
        if self.audit_path is not None:
            with self._lock:
                self.audit_path.parent.mkdir(parents=True, exist_ok=True)
                with self.audit_path.open("a", encoding="utf-8") as handle:
                    handle.write(json.dumps(entry, ensure_ascii=False, default=str) + "\n")
        return entry
