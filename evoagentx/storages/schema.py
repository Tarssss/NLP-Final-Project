from __future__ import annotations

from typing import Any

from pydantic import Field

from ..core.base_config import BaseConfig


class Node(BaseConfig):
    id: str
    type: str
    properties: dict[str, Any] = Field(default_factory=dict)


class Relation(BaseConfig):
    source: str
    target: str
    type: str
    properties: dict[str, Any] = Field(default_factory=dict)

