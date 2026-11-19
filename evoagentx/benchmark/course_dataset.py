from __future__ import annotations

import json
from pathlib import Path

from ..core.base_config import BaseConfig
from .schema import EvaluationCase


class CourseDataset(BaseConfig):
    """JSON array, {cases: [...]} or JSONL adapter; official cases are external."""

    def load(self, path: str) -> list[dict]:
        source = Path(path)
        text = source.read_text(encoding="utf-8-sig")
        data = [json.loads(line) for line in text.splitlines() if line.strip()] if source.suffix == ".jsonl" else json.loads(text)
        if isinstance(data, dict):
            data = data.get("cases")
        if not isinstance(data, list) or not data:
            raise ValueError("Dataset must contain a nonempty cases array")
        cases = [EvaluationCase.model_validate(item) for item in data]
        if len({case.case_id for case in cases}) != len(cases):
            raise ValueError("Duplicate case_id")
        return [case.model_dump() for case in cases]
