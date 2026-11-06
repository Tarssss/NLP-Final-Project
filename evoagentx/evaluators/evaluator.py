from __future__ import annotations

from typing import Any

from ..core.base_config import BaseConfig


class Evaluator(BaseConfig):
    """把一次运行结果映射成分数。

    TODO(UNFINISHED): 接入 course_dataset 的验收条件/测试用例，
    计算 Task Completion Rate 与 Execution Time，做失败归因。
    """

    def evaluate(self, result: dict[str, Any]) -> dict[str, Any]:
        raise NotImplementedError("UNFINISHED: Evaluator 尚未实现。")

