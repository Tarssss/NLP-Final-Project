from __future__ import annotations

import json
import unittest
from typing import Any

from evoagentx.agents.task_planner import TaskPlanner
from evoagentx.models.base_model import BaseLLM, LLMResponse


THREE_ROLES = [
    {"name": name, "role": name, "capabilities": ["research", "coding", "testing"]}
    for name in ("researcher", "coder", "reviewer")
]

SINGLE_TASK_PLAN = json.dumps([{
    "id": "T1",
    "title": "研究",
    "role": "researcher",
    "description": "研究并输出研究文档",
    "acceptance": [{"type": "output_contains", "value": "研究"}],
}])


class CapturingLLM(BaseLLM):
    name = "CapturingLLM"

    def __init__(self, responses: list[str]):
        self.responses = list(responses)
        self.prompts: list[str] = []

    def generate(self, messages: list[dict[str, Any]], tools=None) -> LLMResponse:
        self.prompts.append("\n".join(str(message.get("content", "")) for message in messages))
        return LLMResponse(content=self.responses.pop(0) if self.responses else "{}")


def multi_task_plan(*, last_role: str = "coder") -> str:
    return json.dumps([
        {"id": "T1", "title": "研究", "role": "researcher",
         "description": "市场与工具研究", "depends_on": []},
        {"id": "T2", "title": "方案", "role": last_role,
         "description": "形成方案与说明", "depends_on": ["T1"]},
    ])


class CompositeGoalGuardTest(unittest.TestCase):
    def test_single_task_plan_for_multi_role_team_retries_then_raises(self) -> None:
        llm = CapturingLLM([SINGLE_TASK_PLAN, SINGLE_TASK_PLAN])
        planner = TaskPlanner(llm=llm, worker_specs=THREE_ROLES, max_tasks=14)

        with self.assertRaisesRegex(ValueError, "只规划了 1 个子任务"):
            planner.plan("制定模拟投资方案，解释配置理由与风险，并准备客户介绍")

        self.assertEqual(len(llm.prompts), 2)
        self.assertIn("只规划了 1 个子任务", llm.prompts[1])

    def test_retry_with_hint_then_multi_task_plan_succeeds(self) -> None:
        llm = CapturingLLM([SINGLE_TASK_PLAN, multi_task_plan()])
        planner = TaskPlanner(llm=llm, worker_specs=THREE_ROLES, max_tasks=14)

        tasks = planner.plan("完成研究并形成方案")

        self.assertEqual([task["id"] for task in tasks], ["T1", "T2"])
        self.assertIn("只规划了 1 个子任务", llm.prompts[1])

    def test_explicit_single_action_plan_is_allowed_for_multi_role_team(self) -> None:
        plan = json.dumps([{
            "id": "T1", "title": "摘要", "role": "researcher",
            "description": "目标为单一动作：将给定文本压缩为一段摘要。",
        }])
        llm = CapturingLLM([plan])
        planner = TaskPlanner(llm=llm, worker_specs=THREE_ROLES, max_tasks=14)

        self.assertEqual(len(planner.plan("摘要这段文本")), 1)
        self.assertEqual(len(llm.prompts), 1)

    def test_unavailable_role_is_still_rejected(self) -> None:
        llm = CapturingLLM([multi_task_plan(last_role="designer")])
        planner = TaskPlanner(llm=llm, worker_specs=THREE_ROLES, max_tasks=14)

        with self.assertRaisesRegex(ValueError, "不可用角色"):
            planner.plan("完成研究并形成设计方案")


class PlannerPromptDisciplineTest(unittest.TestCase):
    def test_prompt_requires_composite_coverage_and_revision_closure(self) -> None:
        llm = CapturingLLM([SINGLE_TASK_PLAN, SINGLE_TASK_PLAN])
        planner = TaskPlanner(llm=llm, worker_specs=THREE_ROLES, max_tasks=14)

        with self.assertRaises(ValueError):
            planner.plan("任意复合目标")

        prompt = "".join(llm.prompts)
        for fragment in (
            "复合目标覆盖纪律",
            "（4b）修订应用必须落成显式子任务",
            "canonical_revision list 确认",
            "不得共用同一正本文件",
        ):
            self.assertIn(fragment, prompt)


if __name__ == "__main__":
    unittest.main()
