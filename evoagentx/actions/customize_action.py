from __future__ import annotations

from .action import Action, ActionInput, ActionOutput


class CustomizeAction(Action):
    """TODO(UNFINISHED): 通过 prompt 让 LLM 动态生成新动作。"""

    name: str = "customize_action"

    def execute(self, inputs: ActionInput) -> ActionOutput:
        raise NotImplementedError("UNFINISHED: CustomizeAction 尚未实现。")

