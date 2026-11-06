from __future__ import annotations

from abc import abstractmethod

from ..core.base_config import BaseConfig


class Optimizer(BaseConfig):
    """workflow / prompt / Agent 进化的统一入口。"""

    @abstractmethod
    def optimize(self, task: str, population: list) -> list:
        raise NotImplementedError


class SEWOptimizer(Optimizer):
    """Self-Evolving Workflow 优化器。

    TODO(UNFINISHED): 生成 workflow 候选 → 评估 → 选择/变异 → 迭代，
    用任务完成率与耗时作为适应度；需接入 evaluator 与 LLM。
    """

    def optimize(self, task: str, population: list) -> list:
        raise NotImplementedError("UNFINISHED: SEWOptimizer 尚未实现。")

