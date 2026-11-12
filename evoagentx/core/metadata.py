from __future__ import annotations

from typing import Any

from pydantic import Field

from .base_config import BaseConfig


class Metadata(BaseConfig):
    """工具/动作调用的元信息。"""

    name: str = ""
    args: dict[str, Any] = Field(default_factory=dict)

