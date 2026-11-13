from __future__ import annotations

from .action import Action, ActionInput, ActionOutput
from ..models.base_model import BaseLLM


class CustomizeActionInput(ActionInput):
    prompt: str
    context: str = ""


class CustomizeAction(Action):
    """A configurable prompt action; model-generated Python is never executed."""

    name: str = "customize_action"
    llm: BaseLLM | None = None
    system_prompt: str = "Complete the requested text transformation using the supplied context."

    def execute(self, inputs: ActionInput) -> ActionOutput:
        prompt = getattr(inputs, "prompt", "")
        if self.llm is None or not prompt.strip():
            return ActionOutput(success=False, error="A configured model and nonempty prompt are required")
        output = self.llm.generate([
            {"role": "system", "content": self.system_prompt},
            {"role": "user", "content": prompt + "\n\nContext:\n" + getattr(inputs, "context", "")},
        ])
        return ActionOutput(success=bool(output.content.strip()), result=output.content,
                            error="" if output.content.strip() else "Empty model response")

