from __future__ import annotations

from abc import abstractmethod
from typing import Any

from pydantic import Field

from ..core.base_config import BaseConfig
from ..core.exception import ToolError


class ToolResult(BaseConfig):
    success: bool = True
    result: Any = None
    error: str = ""
    tool_name: str = ""
    elapsed_seconds: float = 0.0


class Tool(BaseConfig):
    """工具基类。子类声明 name / description / inputs / required。"""

    name: str = ""
    description: str = ""
    inputs: dict[str, dict[str, Any]] = Field(default_factory=dict)
    required: list[str] | None = None

    def get_tool_schema(self) -> dict[str, Any]:
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": {
                    "type": "object",
                    "properties": self.inputs,
                    "required": self.required or [],
                },
            },
        }

    @abstractmethod
    def run(self, **kwargs: Any) -> Any:
        raise NotImplementedError

    def __call__(self, **kwargs: Any) -> ToolResult:
        import time

        start = time.time()
        try:
            result = self.run(**kwargs)
            return ToolResult(
                success=True,
                result=result,
                tool_name=self.name,
                elapsed_seconds=time.time() - start,
            )
        except ToolError as exc:
            return ToolResult(
                success=False,
                error=str(exc),
                tool_name=self.name,
                elapsed_seconds=time.time() - start,
            )

