from __future__ import annotations

from typing import Any
from .runner import EvaluationRunner
from .schema import EvaluationCase


class Benchmark(EvaluationRunner):
    def run(self, dataset: list[dict[str, Any]] | None = None) -> dict[str, Any]:
        if dataset is not None:
            self.cases = [EvaluationCase.model_validate(item) for item in dataset]
        return super().run()
