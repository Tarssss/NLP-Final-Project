from __future__ import annotations

import json
from graphlib import CycleError, TopologicalSorter
from typing import Any

from pydantic import Field

from ..core.module_utils import parse_json_from_text
from .agent import Agent


def validate_tasks(data: Any, max_tasks: int | None = None) -> list[dict[str, Any]]:
    """Normalize a plan without dropping dependencies or silently repairing cycles."""
    if isinstance(data, dict):
        data = data.get("tasks", [data])
    if not isinstance(data, list) or not data:
        raise ValueError("任务计划必须是非空 JSON 数组")
    if max_tasks is not None and len(data) > max_tasks:
        raise ValueError(f"任务计划超过限制 {max_tasks}；不能截断依赖图")
    tasks: list[dict[str, Any]] = []
    for index, item in enumerate(data, 1):
        if not isinstance(item, dict):
            raise ValueError(f"第 {index} 个任务必须是对象")
        task = dict(item)
        task_id = str(item.get("id") or f"task-{index}")
        description = str(item.get("description") or item.get("title") or "").strip()
        if not description:
            raise ValueError(f"任务 {task_id} 缺少描述")
        dependencies = item.get("depends_on", [])
        if not isinstance(dependencies, list) or not all(isinstance(d, str) for d in dependencies):
            raise ValueError(f"任务 {task_id} 的 depends_on 必须是字符串数组")
        acceptance = item.get("acceptance", [])
        if not isinstance(acceptance, list) or not all(isinstance(rule, (dict, str)) for rule in acceptance):
            raise ValueError(f"任务 {task_id} 的 acceptance 必须是验收规则数组")
        retries = item.get("max_retries")
        if retries is not None and (isinstance(retries, bool) or not isinstance(retries, int) or retries < 0 or retries > 5):
            raise ValueError(f"任务 {task_id} 的 max_retries 必须在 0 到 5 之间")
        if retries is None:
            task.pop("max_retries", None)
        task.update(id=task_id, title=str(item.get("title") or item.get("task") or task_id),
                    role=str(item.get("role") or "general"), description=description,
                    depends_on=list(dict.fromkeys(dependencies)))
        tasks.append(task)
    ids = [task["id"] for task in tasks]
    if len(set(ids)) != len(ids):
        raise ValueError("任务 id 不能重复")
    known = set(ids)
    for task in tasks:
        missing = set(task["depends_on"]) - known
        if missing:
            raise ValueError(f"任务 {task['id']} 引用了不存在的依赖: {sorted(missing)}")
    try:
        tuple(TopologicalSorter({task["id"]: task["depends_on"] for task in tasks}).static_order())
    except CycleError as exc:
        raise ValueError(f"任务依赖存在环，无法调度: {exc.args[1]}") from exc
    return tasks


class TaskPlanner(Agent):
    """Use the configured model to produce a validated dependency DAG."""

    role: str = "manager"
    capabilities: list[str] = Field(default_factory=lambda: ["planning", "decomposition"])
    worker_specs: list[dict[str, Any]] = Field(default_factory=list)

    def plan(self, goal: str, max_tasks: int = 8) -> list[dict[str, Any]]:
        if self.llm is None:
            raise ValueError("TaskPlanner 未配置 LLM")
        system = (
            "你是任务规划器。将目标拆成可执行的有向无环任务图，只输出 JSON 数组。"
            "每个元素包含 id（唯一字符串）、title、role（researcher/coder/reviewer/general）、"
            "description（具体操作和验收标准）、depends_on（前置任务 id 数组）。"
            "只有真正独立的任务才没有依赖；下游将显式收到前置任务的输出文本。"
            "每个 Agent 的文件目录独立，不得假定可以读取其他 Agent 的文件。"
            "可以加 capabilities（必需能力数组）和 max_retries（0 到 5）。"
            "不要编造用户尚未提供的事实；缺少必要信息时返回 "
            '{"clarification":"需要向用户确认的问题"}。'
        )
        if self.worker_specs:
            system += (
                "\n实际可用 Worker 如下。只能使用其中已有的 role/capabilities；"
                "不要为不可用角色安排任务，缺少必要能力时请求用户澄清：\n"
                + json.dumps(self.worker_specs, ensure_ascii=False)
            )
        response = self.llm.generate([
            {"role": "system", "content": system},
            {"role": "user", "content": f"目标：{goal}\n最多 {max_tasks} 个子任务。"},
        ])
        data = parse_json_from_text(response.content)
        if isinstance(data, dict) and data.get("clarification"):
            raise ClarificationRequired(str(data["clarification"]))
        tasks = validate_tasks(data, max_tasks=max_tasks)
        if self.worker_specs:
            for task in tasks:
                role = task["role"].lower()
                if not any(role in {"general", "any", str(spec.get("role", "general")).lower(),
                                    *(str(c).lower() for c in spec.get("capabilities", []))}
                           for spec in self.worker_specs):
                    raise ValueError(f"任务 {task['id']} 请求了不可用角色: {task['role']}")
        return tasks


class ClarificationRequired(ValueError):
    """Planning needs a human answer; the manager may route it through HITL."""
