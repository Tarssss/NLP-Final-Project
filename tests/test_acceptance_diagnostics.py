from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from evoagentx.evaluators.evaluator import Evaluator


class FileDiagnosticTest(unittest.TestCase):
    """并行批次 r2 教训：file_exists 路径失配时 agent 三次盲重试——诊断必须可见。"""

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        ws = Path(self.tmp.name)
        # agent 把签发记录写在工作区根目录，而验收规则带了所有者前缀（双重路径）
        (ws / "signoff_record.md").write_text("conditional", encoding="utf-8")
        (ws / "draft.md").write_text("draft body", encoding="utf-8")
        self.evaluator = Evaluator()
        self.workspace = ws

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_file_exists_failure_reports_checked_path_and_entries(self) -> None:
        result = self.evaluator.check(
            {"type": "file_exists", "path": "release/signoff_record.md"},
            output="", workspace=self.workspace)
        self.assertFalse(result["passed"])
        self.assertIn("checked_path", result)
        self.assertTrue(str(result["checked_path"]).endswith(
            str(Path("release") / "signoff_record.md")))
        # 工作区现有文件清单让 agent 一眼看出路径多了一层前缀
        self.assertIn("signoff_record.md", result.get("workspace_entries", []))

    def test_missing_file_reason_includes_checked_path(self) -> None:
        result = self.evaluator.check(
            {"type": "file_exists", "path": "ghost.md"},
            output="", workspace=self.workspace)
        self.assertIn("检查的绝对路径", result["reason"])
        self.assertIn("signoff_record.md", result["reason"])  # 现有条目也在 reason 里

    def test_summarize_reason_carries_diagnostics_for_retry(self) -> None:
        failed = self.evaluator.check(
            {"type": "file_exists", "path": "release/signoff_record.md"},
            output="", workspace=self.workspace)
        summary = self.evaluator.summarize([failed])
        # agent 重试提示的唯一信息源是 reason——必须含诊断
        self.assertIn("Acceptance check failed", summary["reason"])
        self.assertIn("release/signoff_record.md", summary["reason"])
        self.assertIn("signoff_record.md", summary["reason"])

    def test_path_escape_reports_violation_not_crash(self) -> None:
        result = self.evaluator.check(
            {"type": "file_exists", "path": "../outside.md"},
            output="", workspace=self.workspace)
        self.assertFalse(result["passed"])
        self.assertIsNone(result.get("checked_path"))

    def test_file_contains_failure_still_reports_normally(self) -> None:
        result = self.evaluator.check(
            {"type": "file_contains", "path": "draft.md", "value": "missing text"},
            output="", workspace=self.workspace)
        self.assertFalse(result["passed"])
        self.assertEqual(result["reason"], "check failed")


class PlannerAcceptanceDisciplineTest(unittest.TestCase):
    def test_prompt_contains_acceptance_discipline(self) -> None:
        from evoagentx.agents.task_planner import TaskPlanner
        from evoagentx.models.base_model import BaseLLM, LLMResponse

        seen: list[str] = []

        class Capture(BaseLLM):
            name = "Capture"

            def __init__(self, content: str):
                self.content = content

            def generate(self, messages, tools=None):
                seen.append(messages[0]["content"])
                return LLMResponse(content=self.content)

        valid_plan = json.dumps(
            [{"id": "T1", "title": "t", "role": "general", "description": "d"}])
        planner = TaskPlanner(llm=Capture(valid_plan),
                              worker_specs=[{"name": "a", "role": "researcher", "capabilities": ["research"]}],
                              max_tasks=14)
        planner.plan("x")
        system = seen[0]
        for fragment in ("（8）验收规则纪律", "不得叠加所有者前缀", "不得发明任务未要求的交付形式",
                         "与承担角色的工具集匹配"):
            self.assertIn(fragment, system)


if __name__ == "__main__":
    unittest.main()
