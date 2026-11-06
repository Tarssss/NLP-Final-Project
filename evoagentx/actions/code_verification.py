from __future__ import annotations

from .action import Action, ActionInput, ActionOutput


class CodeVerification(Action):
    """TODO(UNFINISHED): 在沙箱内运行测试，验证生成代码的正确性。"""

    name: str = "code_verification"

    def execute(self, inputs: ActionInput) -> ActionOutput:
        raise NotImplementedError("UNFINISHED: CodeVerification 尚未实现。")

