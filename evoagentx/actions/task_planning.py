from __future__ import annotations

from typing import Any

from pydantic import Field

from ..models.base_model import BaseLLM
from .action import Action, ActionInput, ActionOutput


class TaskPlanningInput(ActionInput):
    goal: str = Field(min_length=1)
    max_tasks: int = Field(default=14, ge=1, le=100)


class TaskPlanning(Action):
    """Action interface over the same validated TaskPlanner used by the manager."""

    name: str = "task_planning"
    description: str = "将高层目标分解为经过依赖校验的任务图。"
    planner: Any = Field(default=None, exclude=True)
    llm: BaseLLM | None = None
    worker_specs: list[dict[str, Any]] = Field(default_factory=list)

    def execute(self, inputs: TaskPlanningInput) -> ActionOutput:
        # Local import avoids the Agent -> actions -> TaskPlanner -> Agent cycle.
        from ..agents.task_planner import TaskPlanner

        planner = self.planner or TaskPlanner(llm=self.llm, worker_specs=self.worker_specs)
        try:
            return ActionOutput(success=True, result=planner.plan(inputs.goal, max_tasks=inputs.max_tasks))
        except (ValueError, RuntimeError) as exc:
            return ActionOutput(success=False, error=f"{type(exc).__name__}: {exc}")
