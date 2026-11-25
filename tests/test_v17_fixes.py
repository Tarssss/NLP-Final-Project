from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from evoagentx.evaluators.evaluator import Evaluator


class PathConventionNormalizationTest(unittest.TestCase):
    """串行批次 ser-r3 教训：/workspace/<owner>/<path> 前缀的验收路径必须规范化后重试。"""

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        ws = Path(self.tmp.name) / "workspaces" / "release"
        ws.mkdir(parents=True)
        (ws / "signoff_record.md").write_text("conditional", encoding="utf-8")
        self.evaluator = Evaluator()
        self.workspace = ws

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_workspace_owner_prefixed_path_now_passes(self) -> None:
        """ser-r3 的原始失败路径：/workspace/release/signoff_record.md → 规范化后通过。"""
        result = self.evaluator.check(
            {"type": "file_exists", "path": "/workspace/release/signoff_record.md"},
            output="", workspace=self.workspace)
        self.assertTrue(result["passed"], result["reason"])
        self.assertEqual(result.get("normalized_from"), "release/signoff_record.md")

    def test_real_relative_path_still_passes_without_normalization(self) -> None:
        result = self.evaluator.check(
            {"type": "file_exists", "path": "signoff_record.md"},
            output="", workspace=self.workspace)
        self.assertTrue(result["passed"])
        self.assertIsNone(result.get("normalized_from"))

    def test_true_missing_file_still_fails_with_tried_paths(self) -> None:
        result = self.evaluator.check(
            {"type": "file_exists", "path": "/workspace/release/ghost.md"},
            output="", workspace=self.workspace)
        self.assertFalse(result["passed"])
        self.assertIn("尝试路径", result["reason"])
        self.assertIn("ghost.md", result["reason"])

    def test_summarize_carries_tried_paths(self) -> None:
        failed = self.evaluator.check(
            {"type": "file_exists", "path": "/workspace/release/ghost.md"},
            output="", workspace=self.workspace)
        summary = self.evaluator.summarize([failed])
        self.assertIn("Acceptance check failed", summary["reason"])
        self.assertIn("ghost.md", summary["reason"])

    def test_file_contains_uses_normalized_path(self) -> None:
        result = self.evaluator.check(
            {"type": "file_contains", "path": "/workspace/release/signoff_record.md",
             "value": "conditional"},
            output="", workspace=self.workspace)
        self.assertTrue(result["passed"], result["reason"])


class GatewayRetryHardeningTest(unittest.TestCase):
    def test_504_retries_with_longer_backoff_then_recovers(self) -> None:
        from evoagentx.models import hkgai_model
        from evoagentx.models.hkgai_model import HKGAILM

        sleeps: list[float] = []
        calls: list[int] = []

        class FakeResp:
            def __init__(self, status: int, body: dict):
                self.status_code = status
                self._body = body

            def json(self):
                return self._body

            def raise_for_status(self):
                return None

        def fake_post(url, headers=None, json=None, timeout=None):
            calls.append(1)
            if len(calls) < 3:
                return FakeResp(504, {})
            return FakeResp(200, {"choices": [{"message": {"role": "assistant",
                                                           "content": "ok"}}],
                                  "finish_reason": "stop", "usage": {}})

        real_sleep = hkgai_model.time.sleep
        with mock.patch.object(hkgai_model.httpx, "post", fake_post):
            hkgai_model.time.sleep = lambda s: sleeps.append(s) or real_sleep(0)
            try:
                llm = HKGAILM(base_url="https://unit.test/v1", model="m", api_key="k",
                              timeout=5, max_retries=2, temperature=0, max_tokens=32)
                response = llm.generate([{"role": "user", "content": "hi"}])
            finally:
                hkgai_model.time.sleep = real_sleep
        self.assertEqual(response.content, "ok")
        self.assertEqual(len(calls), 3)
        # 退避加固后：attempt0 → 5s，attempt1 → 10s（旧上限 8s 不够）
        real = [s for s in sleeps if s is not None]
        self.assertEqual(real, [5, 10])


class PlannerPathDisciplineTest(unittest.TestCase):
    def test_prompt_contains_acceptance_path_discipline(self) -> None:
        from evoagentx.agents.task_planner import TaskPlanner
        from evoagentx.models.base_model import BaseLLM, LLMResponse

        seen: list[str] = []

        class Capture(BaseLLM):
            name = "Capture"

            def __init__(self, content: str):
                self.content = content

            def generate(self, messages, tools=None):
                seen.append(messages[0]["content"])
                return LLMResponse(content=json.dumps(
                    [{"id": "T1", "title": "t", "role": "general", "description": "d"}]))

        planner = TaskPlanner(llm=Capture(json.dumps(
            [{"id": "T1", "title": "t", "role": "general", "description": "d"}])),
            worker_specs=[{"name": "a", "role": "researcher", "capabilities": ["research"]}],
            max_tasks=14)
        planner.plan("x")
        system = seen[0]
        for fragment in ("（8）验收规则纪律", "相对执行该子任务的 Agent 工作目录",
                         "禁止 /workspace/ 等容器或绝对前缀",
                         "（9）链关键任务", "max_retries: 2"):
            self.assertIn(fragment, system)


if __name__ == "__main__":
    unittest.main()
