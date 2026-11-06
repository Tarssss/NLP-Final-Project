from __future__ import annotations

from ..core.base_config import BaseConfig
from .action import Action, ActionInput, ActionOutput


class TaskPlanningInput(ActionInput):
    goal: str = ""


class TaskPlanning(Action):
    """把高层目标拆成子任务列表。

    TODO(UNFINISHED): 用 LLM + 工具 schema 生成真正可执行的计划，
    当前只返回占位计划，需要接 DeepSeek/HKGAI 与任务图。
    """

    name: str = "task_planning"
    description: str = "将高层任务分解为有序子任务。"

    def execute(self, inputs: TaskPlanningInput) -> ActionOutput:
        plan = [{"step": 1, "task": f"理解目标: {inputs.goal}"}, {"step": 2, "task": "分解与委派（占位）"}]
        return ActionOutput(success=True, result=plan)

