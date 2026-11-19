from __future__ import annotations

from ..core.base_config import BaseConfig


class TaskCompletionRate(BaseConfig):
    """任务完成率 = 成功的子任务 / 全部子任务（按验收条件判定，非 Agent 自报）。"""

    completed: int = 0
    total: int = 0

    def value(self) -> float:
        if self.total == 0:
            return 0.0
        return self.completed / self.total


class ExecutionTime(BaseConfig):
    """从任务分配到最终输出生成的总耗时（秒）。"""

    seconds: float = 0.0

