from __future__ import annotations

import html
import json
import os
import re
from typing import Any, Literal
from urllib.parse import urlencode, quote
from urllib.request import Request, urlopen

from .tool import Tool


class SearchTool(Tool):
    """Wikipedia text search without credentials, or Brave general web search."""

    name: str = "search"
    description: str = "Search configured Wikipedia or Brave backend; return title, URL and snippet."
    inputs: dict[str, dict[str, Any]] = {
        "query": {"type": "string", "description": "Search keywords"},
        "limit": {"type": "integer", "minimum": 1, "maximum": 10},
    }
    required: list[str] | None = ["query"]
    backend: Literal["wikipedia", "brave"] = "wikipedia"
    language: str = "en"
    timeout: float = 15

    def run(self, **kwargs: Any) -> Any:
        query = str(kwargs["query"]).strip()
        limit = kwargs.get("limit", 5)
        if not query or not isinstance(limit, int) or not 1 <= limit <= 10:
            raise ValueError("query must be nonempty and limit must be 1..10")
        headers = {"User-Agent": "NLPFinalProject/1.0 (educational text research)", "Accept": "application/json"}
        if self.backend == "brave":
            key = os.getenv("BRAVE_SEARCH_API_KEY")
            if not key:
                raise ValueError("BRAVE_SEARCH_API_KEY is required for the Brave backend")
            headers["X-Subscription-Token"] = key
            url = "https://api.search.brave.com/res/v1/web/search?" + urlencode({"q": query, "count": limit})
        else:
            if not re.fullmatch(r"[a-z]{2,12}", self.language):
                raise ValueError("language must be a Wikipedia language code")
            url = f"https://{self.language}.wikipedia.org/w/api.php?" + urlencode({
                "action": "query", "list": "search", "srsearch": query, "srlimit": limit, "format": "json"})
        with urlopen(Request(url, headers=headers), timeout=self.timeout) as response:
            payload = response.read(2_000_001)
        if len(payload) > 2_000_000:
            raise ValueError("Search response exceeds size limit")
        data = json.loads(payload)
        if "error" in data:
            raise ValueError(f"Search backend error: {data['error']}")
        if self.backend == "brave":
            entries = data.get("web", {}).get("results", [])
            return [{"title": item["title"], "url": item["url"],
                     "snippet": html.unescape(re.sub(r"<[^>]*>", "", item.get("description", "")))}
                    for item in entries[:limit]]
        return [{"title": item["title"],
                 "url": f"https://{self.language}.wikipedia.org/wiki/" + quote(item["title"].replace(" ", "_")),
                 "snippet": html.unescape(re.sub(r"<[^>]*>", "", item.get("snippet", "")))}
                for item in data.get("query", {}).get("search", [])[:limit]]
