from __future__ import annotations

import json
from pydantic import Field
from ..core.base_config import BaseConfig


class ContextManager(BaseConfig):
    """Bound retrieved context by characters without claiming exact token counts."""

    max_chars: int = Field(default=4000, gt=0)
    per_record_chars: int = Field(default=1200, gt=0)

    def format_memories(self, records: list[dict]) -> str:
        excerpts = []
        used = 0
        for record in records:
            selected = {key: record[key] for key in
                        ("task", "success", "verified", "lessons", "output", "retrieval_score")
                        if key in record}
            text = json.dumps(selected, ensure_ascii=False)[:self.per_record_chars]
            available = self.max_chars - used - (1 if excerpts else 0)
            if available <= 0:
                break
            text = text[:available]
            excerpts.append(text)
            used += len(text) + (1 if len(excerpts) > 1 else 0)
        return "\n".join(excerpts)
