from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import httpx

from evoagentx.agents.action_agent import ActionAgent
from evoagentx.benchmark.course_dataset import CourseDataset
from evoagentx.benchmark.runner import EvaluationRunner
from evoagentx.benchmark.schema import EvaluationCase
from evoagentx.agents.agent_manager import AgentManager
from evoagentx.agents.task_planner import TaskPlanner
from evoagentx.evaluators.evaluator import Evaluator
from evoagentx.memory.long_term_memory import LongTermMemory
from evoagentx.memory.memory_manager import MemoryManager
from evoagentx.models.base_model import BaseLLM, LLMResponse
from evoagentx.models.hkgai_model import HKGAILM
from evoagentx.tools.file_tool import FileTool
from evoagentx.config import Config


class SequenceLLM(BaseLLM):
    def __init__(self, responses):
        self.responses = iter(responses)

    def generate(self, messages, tools=None):
        return next(self.responses)


def call(arguments, name="file_tool"):
    return LLMResponse(tool_calls=[{"id": "call-1", "function": {"name": name, "arguments": arguments}}])


class EvaluationAndLoopTests(unittest.TestCase):
    def test_single_agent_keeps_backend_and_rejects_mixed_budgets(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg = Config(llm_config={"llm_type": "MockLLM"}, runtime_dir=tmp, agents=[
                {"name": "one", "role": "researcher", "tools": ["search"],
                 "search_config": {"backend": "brave"}, "max_steps": 4},
                {"name": "two", "role": "coder", "tools": ["file_tool"], "max_steps": 4}])
            manager = cfg.build_manager(single_agent=True)
            agent = manager.agents[0]
            self.assertEqual(agent.max_steps, 4)
            self.assertEqual(next(t for t in agent.tools if t.name == "search").backend, "brave")
            cfg.agents[1]["max_steps"] = 5
            with self.assertRaises(ValueError):
                cfg.build_manager(single_agent=True)

    def test_evaluator_does_not_accept_self_claims_or_empty_criteria(self):
        evaluator = Evaluator()
        output = {"execution_success": True, "results": [{"output": "success"}]}
        self.assertFalse(evaluator.evaluate({"case": {"acceptance": []}, "result": output})["completed"])
        score = evaluator.evaluate({"case": {"acceptance": ["all work completed"]}, "result": output})
        self.assertFalse(score["verified"])
        self.assertFalse(evaluator.check({"type": "json_equals", "value": {"x": 1}}, '{"x":2}')["passed"])

    def test_file_acceptance_rejects_escape_and_zero_tests(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "test_empty.py").write_text("print('Ran 1 tests')\n", encoding="utf-8")
            evaluator = Evaluator()
            self.assertFalse(evaluator.check({"type": "file_exists", "path": "../escape"}, "", root)["passed"])
            self.assertFalse(evaluator.check({"type": "python_unittest", "path": "test_empty.py"}, "", root)["passed"])
            (root / "test_valid.py").write_text("import unittest\nclass Test(unittest.TestCase):\n def test_math(self): self.assertEqual(2+2,4)\n", encoding="utf-8")
            self.assertTrue(evaluator.check({"type": "python_unittest", "path": "test_valid.py"}, "", root)["passed"])

    def test_tool_arguments_recover_and_critical_call_is_denied(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "keep.txt").write_text("retain", encoding="utf-8")
            agent = ActionAgent(name="test", tools=[FileTool(workspace=root)], llm=SequenceLLM([
                call("not json"), LLMResponse(tool_calls=[{"function": "invalid"}]),
                call(json.dumps({"mode": "delete", "path": "keep.txt"})), LLMResponse(content="Unable to delete")]))
            agent.run("delete")
            self.assertEqual(len(agent.tool_events), 3)
            self.assertTrue(all(not e["result"]["success"] for e in agent.tool_events))
            self.assertTrue((root / "keep.txt").exists())

    def test_memory_off_disables_reads_and_writes_and_loop_has_budget(self):
        with tempfile.TemporaryDirectory() as tmp:
            memory = LongTermMemory(storage_path=Path(tmp) / "memory.jsonl")
            manager = MemoryManager(long_term=memory)
            agent = ActionAgent(name="a", tools=[FileTool(workspace=Path(tmp))],
                                llm=SequenceLLM([call('{"mode":"read","path":"missing.txt"}')]),
                                long_term_memory=memory, memory_manager=manager,
                                use_long_term_memory=False, max_steps=1)
            with patch.object(MemoryManager, "retrieve", side_effect=AssertionError("memory read")):
                self.assertIn("max_steps", agent.run("task"))
            self.assertFalse(agent.last_run_success)
            self.assertFalse(memory.storage_path.exists())

    def test_hkgai_retries_transient_failure_not_authentication_failure(self):
        request = httpx.Request("POST", "https://example.invalid/chat/completions")
        success = httpx.Response(200, request=request, json={"choices": [{"message": {"content": "ok"}}]})
        llm = HKGAILM(api_key="test-placeholder", base_url="https://example.invalid", max_retries=1)
        with patch("httpx.post", side_effect=[httpx.Response(503, request=request), success]) as post, patch("time.sleep"):
            self.assertEqual(llm.generate([]).content, "ok")
            self.assertEqual(post.call_count, 2)
        with patch("httpx.post", return_value=httpx.Response(401, request=request)) as post:
            with self.assertRaises(httpx.HTTPStatusError):
                llm.generate([])
            self.assertEqual(post.call_count, 1)

    def test_runner_preserves_exception_and_dataset_rejects_duplicate_ids(self):
        planner = TaskPlanner(llm=SequenceLLM([LLMResponse(content="invalid plan")]))
        worker = ActionAgent(name="w", llm=SequenceLLM([]))
        run = EvaluationRunner(manager=AgentManager(agents=[worker]), planner=planner,
                               cases=[EvaluationCase(case_id="bad", goal="test")]).run()
        self.assertEqual(run["completion_rate"], 0)
        self.assertIn("error", run["cases"][0]["result"])
        broken = EvaluationRunner(manager=AgentManager(agents=[worker]),
                                  manager_factory=lambda case: (_ for _ in ()).throw(ValueError("setup failed")),
                                  cases=[EvaluationCase(case_id="one", goal="a"), EvaluationCase(case_id="two", goal="b")]).run()
        self.assertEqual(broken["total"], 2)
        self.assertEqual(broken["completed"], 0)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "cases.jsonl"
            path.write_text('\n'.join([json.dumps({"case_id": "same", "goal": "x"})] * 2), encoding="utf-8")
            with self.assertRaises(ValueError):
                CourseDataset().load(str(path))


if __name__ == "__main__":
    unittest.main()
