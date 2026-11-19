from __future__ import annotations

from abc import abstractmethod
from typing import Any

from pydantic import Field

from ..core.base_config import BaseConfig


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
                    "additionalProperties": False,
                },
            },
        }

    @abstractmethod
    def run(self, **kwargs: Any) -> Any:
        raise NotImplementedError

    def approval_action(self, args: dict[str, Any]) -> str:
        operation = args.get("mode", args.get("command", ""))
        return f"{self.name}.{operation}".rstrip(".")

    def __call__(self, **kwargs: Any) -> ToolResult:
        import time

        start = time.perf_counter()
        try:
            missing = [key for key in self.required or [] if key not in kwargs]
            if missing:
                raise ValueError(f"Missing required arguments: {', '.join(missing)}")
            unknown = set(kwargs) - set(self.inputs)
            if unknown:
                raise ValueError(f"Unknown arguments: {', '.join(sorted(unknown))}")
            result = self.run(**kwargs)
            failed = isinstance(result, dict) and result.get("returncode", 0) != 0
            return ToolResult(
                success=not failed,
                result=result,
                error=str(result.get("output", "Process failed")) if failed else "",
                tool_name=self.name,
                elapsed_seconds=time.perf_counter() - start,
            )
        except Exception as exc:
            return ToolResult(
                success=False,
                error=str(exc),
                tool_name=self.name,
                elapsed_seconds=time.perf_counter() - start,
            )

