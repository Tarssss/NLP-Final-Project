from __future__ import annotations

from typing import Any

from pydantic import Field

from ..core.base_config import BaseConfig


class EvaluationCase(BaseConfig):
    """课程闭集评测用例的统一结构。"""

    case_id: str
    goal: str
    acceptance: list[dict[str, Any] | str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)

