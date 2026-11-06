from __future__ import annotations

from abc import abstractmethod
from typing import Any

from ..core.base_config import BaseConfig
from ..core.module import BaseModule


class ActionInput(BaseConfig):
    """动作输入。子类按 pydantic 字段声明输入参数。"""


class ActionOutput(BaseConfig):
    """动作输出。"""

    success: bool = True
    result: Any = None
    error: str = ""


class Action(BaseModule):
    """动作基类：Agent 可选的动作单元，内部可组合 Tool。"""

    name: str = ""
    description: str = ""

    @abstractmethod
    def execute(self, inputs: ActionInput) -> ActionOutput:
        raise NotImplementedError

    def __call__(self, inputs: ActionInput) -> ActionOutput:
        return self.execute(inputs)

