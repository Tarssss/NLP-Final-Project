from __future__ import annotations

from typing import Any

from ..core.module_utils import parse_json_from_text
from .agent import Agent


class TaskPlanner(Agent):
    """用 LLM 把高层目标分解成带角色的子任务列表。"""

    role: str = "manager"
    capabilities: list[str] = ["planning", "decomposition"]

    def plan(self, goal: str, max_tasks: int = 5) -> list[dict[str, Any]]:
        if self.llm is None:
            raise ValueError("TaskPlanner 未配置 LLM")
        system = (
            "你是任务规划器。把用户目标拆成可并行的子任务，只输出 JSON 数组，"
            "不要输出任何解释或 Markdown。每个元素包含三个字段："
            'title（子任务名）、role（执行该任务的角色，如 researcher/coder/reviewer）、'
            'description（具体要做什么，含验收标准）。'
        )
        user = f"目标：{goal}\n最多拆成 {max_tasks} 个子任务。"
        resp = self.llm.generate(
            [{"role": "system", "content": system}, {"role": "user", "content": user}]
        )
        data = parse_json_from_text(resp.content)
        if isinstance(data, dict):
            data = [data]
        if not isinstance(data, list) or not data:
            return [{"title": goal, "role": "general", "description": goal}]
        tasks: list[dict[str, Any]] = []
        for item in data:
            if not isinstance(item, dict):
                continue
            tasks.append(
                {
                    "title": str(item.get("title") or item.get("task") or "未命名子任务"),
                    "role": str(item.get("role") or "general"),
                    "description": str(item.get("description") or item.get("title") or ""),
                }
            )
        return tasks[:max_tasks]

