from __future__ import annotations

from typing import Any, Literal

from .base_config import BaseConfig
from .module_utils import parse_json_from_text


class Parser(BaseConfig):
    """Parse text or a JSON object/array; callers validate their own schemas.

    JSON mode accepts ordinary or Markdown-wrapped JSON and raises on invalid
    input. It does not repair malformed JSON or claim XML/custom-mode support.
    """

    mode: Literal["str", "json"] = "str"

    def parse(self, text: str) -> str | dict[str, Any] | list[Any]:
        if not isinstance(text, str):
            raise TypeError("Parser input must be text")
        if self.mode == "str":
            return text
        result = parse_json_from_text(text)
        if result is None:
            raise ValueError("No valid JSON object or array found")
        return result

    def __call__(self, text: str) -> str | dict[str, Any] | list[Any]:
        return self.parse(text)

