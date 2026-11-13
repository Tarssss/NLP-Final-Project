from __future__ import annotations

import ast
import re

from .action import Action, ActionInput, ActionOutput


class CodeExtractionInput(ActionInput):
    text: str
    language: str = "python"


class CodeExtraction(Action):
    """Extract fenced Python blocks, or validate an unfenced Python response."""

    name: str = "code_extraction"

    def execute(self, inputs: ActionInput) -> ActionOutput:
        text = getattr(inputs, "text", "")
        language = getattr(inputs, "language", "python").lower()
        if language not in {"python", "py"}:
            return ActionOutput(success=False, error="Only Python extraction is supported")
        pattern = r"^```([^\n`]*)\n(.*?)^```[ \t]*$"
        fences = re.findall(pattern, text.replace("\r\n", "\n"), re.MULTILINE | re.DOTALL)
        blocks = [code.strip() for tag, code in fences if tag.strip().lower() in {"", "py", "python"}]
        if not fences:
            blocks = [text.strip()]
        code = "\n\n".join(blocks)
        if not code:
            return ActionOutput(success=False, error="No Python code found")
        try:
            ast.parse(code)
        except SyntaxError as exc:
            return ActionOutput(success=False, error=f"Invalid Python at line {exc.lineno}: {exc.msg}")
        return ActionOutput(result={"code": code, "blocks": blocks, "language": "python"})
