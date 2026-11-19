from __future__ import annotations

from copy import deepcopy
from graphlib import TopologicalSorter
from typing import Any
from ..core.base_config import BaseConfig


class WorkflowEditor(BaseConfig):
    """Apply explicit human edits to a plan, rejecting invalid dependency graphs."""

    def edit(self, tasks: list[dict[str, Any]], changes: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
        edited = deepcopy(tasks)
        by_id = {task["id"]: task for task in edited}
        if set(changes) - set(by_id):
            raise ValueError("Cannot edit an unknown task")
        for task_id, patch in changes.items():
            if "id" in patch and patch["id"] != task_id:
                raise ValueError("Task identifiers cannot be changed")
            by_id[task_id].update(patch)
        graph = {task["id"]: task.get("depends_on", []) for task in edited}
        if any(dep not in graph for deps in graph.values() for dep in deps):
            raise ValueError("Unknown dependency")
        list(TopologicalSorter(graph).static_order())
        return edited
