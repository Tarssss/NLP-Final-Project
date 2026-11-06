from __future__ import annotations

from .action import Action, ActionInput, ActionOutput


class CodeExtraction(Action):
    """TODO(UNFINISHED): 从 LLM 输出中抽取可执行代码块。"""

    name: str = "code_extraction"

    def execute(self, inputs: ActionInput) -> ActionOutput:
        raise NotImplementedError("UNFINISHED: CodeExtraction 尚未实现。")

