from __future__ import annotations

import json
import unittest
from typing import Any

from evoagentx.agents.task_planner import TaskPlanner
from evoagentx.models.base_model import BaseLLM, LLMResponse

THREE_ROLES = [{"name": n, "role": n, "capabilities": ["research", "coding", "testing"]}
               for n in ("researcher", "coder", "reviewer")]

SINGLE_TASK_PLAN = json.dumps([{
    "id": "T1", "title": "研究", "role": "researcher",
    "description": "研究并输出研究文档",
    "acceptance": [{"type": "output_contains", "value": "研究"}],
}])


class CapturingLLM(BaseLLM):
    """按脚本返回内容，并记录每次收到的全部消息。"""

    name = "CapturingLLM"

    def __init__(self, responses: list[str]):
        self.responses = list(responses)
        self.prompts: list[str] = []

    def generate(self, messages: list[dict[str, Any]], tools=None) -> LLMResponse:
        self.prompts.append("\n".join(str(m.get("content", "")) for m in messages))
        return LLMResponse(content=self.responses.pop(0) if self.responses else "{}")


class CompositeGoalGuardTest(unittest.TestCase):
    def test_single_task_plan_for_multi_role_team_retries_then_raises(self) -> None:
        llm = CapturingLLM([SINGLE_TASK_PLAN, SINGLE_TASK_PLAN])
        planner = TaskPlanner(llm=llm, worker_specs=THREE_ROLES, max_tasks=14)
        with self.assertRaises(ValueError) as ctx:
            planner.plan("制定模拟投资方案，解释配置理由与风险，并准备一份我能看懂的介绍")
        self.assertIn("只规划了 1 个子任务", str(ctx.exception))
        # 两次调用：第二次的用户提示携带明确纠偏信息
        self.assertEqual(len(llm.prompts), 2)
        self.assertIn("只规划了 1 个子任务", llm.prompts[1])
        self.assertIn("研究/生产/评审", llm.prompts[1])

    def test_retry_with_hint_then_multi_task_plan_succeeds(self) -> None:
        multi = json.dumps([
            {"id": "T1", "title": "研究", "role": "researcher",
             "description": "市场与工具研究", "depends_on": []},
            {"id": "T2", "title": "配置方案", "role": "researcher",
             "description": "资产配置与理由", "depends_on": ["T1"]},
            {"id": "T3", "title": "风险", "role": "reviewer",
             "description": "组合风险分析", "depends_on": ["T2"]},
            {"id": "T4", "title": "客户说明", "role": "coder",
             "description": "通俗版客户导言", "depends_on": ["T3"]},
        ])
        llm = CapturingLLM([SINGLE_TASK_PLAN, multi])
        planner = TaskPlanner(llm=llm, worker_specs=THREE_ROLES, max_tasks=14)
        tasks = planner.plan("制定模拟投资方案并准备客户介绍")
        self.assertEqual([t["id"] for t in tasks], ["T1", "T2", "T3", "T4"])
        self.assertIn("只规划了 1 个子任务", llm.prompts[1])

    def test_single_role_team_keeps_single_task_plan_allowed(self) -> None:
        llm = CapturingLLM([SINGLE_TASK_PLAN])
        planner = TaskPlanner(llm=llm, worker_specs=[{"name": "solo", "role": "researcher",
                                                      "capabilities": ["research"]}])
        tasks = planner.plan("写一份研究文档")
        self.assertEqual(len(tasks), 1)  # 护栏只针对多角色团队
        self.assertEqual(len(llm.prompts), 1)


class PlannerPromptDisciplineTest(unittest.TestCase):
    def test_prompt_requires_composite_coverage_and_revision_closure(self) -> None:
        llm = CapturingLLM([json.dumps([{"id": "T1", "title": "t", "role": "general",
                                         "description": "d"}])])
        planner = TaskPlanner(llm=llm, worker_specs=THREE_ROLES, max_tasks=14)
        with self.assertRaises(ValueError):
            planner.plan("任意复合目标")
        system_scene = llm.prompts[0]
        # v1.4.1 新增的四条纪律关键字（上一版提示词不含）
        for fragment in ("复合目标覆盖纪律", "（4b）修订应用必须落成显式子任务",
                         "canonical_revision list 确认", "不得共用同一正本文件",
                         "裁决唯一修复路线", "禁止两条路线并存"):
            self.assertIn(fragment, "".join(llm.prompts))


if __name__ == "__main__":
    unittest.main()
