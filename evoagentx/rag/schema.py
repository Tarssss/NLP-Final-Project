from __future__ import annotations

from typing import Any

from pydantic import Field

from ..core.base_config import BaseConfig


class Document(BaseConfig):
    id: str = ""
    text: str = ""
    metadata: dict[str, Any] = Field(default_factory=dict)

