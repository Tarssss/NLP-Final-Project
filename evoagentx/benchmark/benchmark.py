from __future__ import annotations

from typing import Any

from ..core.base_config import BaseConfig
from .measures import ExecutionTime, TaskCompletionRate


class Benchmark(BaseConfig):
    """评测入口。

    TODO(UNFINISHED): 加载最终闭集 Test Set，逐任务运行并自动记录指标；
    支持重复运行、超时、可复现配置与失败归因。
    """

    def run(self, dataset: list[dict[str, Any]]) -> dict[str, Any]:
        raise NotImplementedError("UNFINISHED: Benchmark 尚未实现。")

