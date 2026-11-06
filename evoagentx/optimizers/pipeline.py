from __future__ import annotations

from typing import Any

from ..core.base_config import BaseConfig
from ..evaluators.evaluator import Evaluator
from .optimizer import Optimizer


class EvolutionPipeline(BaseConfig):
    """执行记录 → 评估 → 优化 workflow → 应用新版本的进化闭环。"""

    optimizer: Optimizer
    evaluator: Evaluator | None = None
    history: list[dict[str, Any]] = []

    def observe(self, run_result: dict[str, Any], score: dict[str, Any]) -> None:
        self.history.append({"run": run_result, "score": score})

    def evolve(self, task: str, population: list) -> list:
        return self.optimizer.optimize(task, population)

