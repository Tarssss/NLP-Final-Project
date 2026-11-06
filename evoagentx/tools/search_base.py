from __future__ import annotations

from typing import Any

from .tool import Tool


class SearchTool(Tool):
    """互联网搜索与数据检索。

    TODO(UNFINISHED): 接入搜索 API（如 SerpAPI/DDGS/自定义检索），
    统一返回 {title, url, snippet}[]。
    """

    name: str = "search"
    description: str = "搜索互联网并返回结果摘要。"
    inputs: dict[str, dict[str, Any]] = {
        "query": {"type": "string", "description": "搜索关键词"},
    }
    required: list[str] | None = ["query"]

    def run(self, **kwargs: Any) -> Any:
        raise NotImplementedError("UNFINISHED: SearchTool 尚未实现。")

