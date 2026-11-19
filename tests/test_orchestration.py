from __future__ import annotations

import json
import tempfile
import threading
import unittest
from pathlib import Path
from typing import Any, Callable

from pydantic import Field

from evoagentx.agents.agent import Agent
from evoagentx.agents.agent_manager import AgentManager
from evoagentx.agents.task_planner import TaskPlanner, validate_tasks
from evoagentx.actions.task_planning import TaskPlanning, TaskPlanningInput
from evoagentx.agents.agent_generator import AgentGenerator
from evoagentx.agents.workflow_reviewer import WorkflowReviewer
from evoagentx.communication.bus import MessageBus
from evoagentx.communication.conversation import ChatSession
from evoagentx.config import Config
from evoagentx.models.base_model import BaseLLM, LLMResponse
from evoagentx.utils.workspace import AgentWorkspace


class Worker(Agent):
    respond: Callable[[str], str] = Field(exclude=True)
    seen: list[str] = Field(default_factory=list)
    tool_events: list[dict] = Field(default_factory=list)

    def run(self, task: str) -> str:
        self.seen.append(task)
        return self.respond(task)


class FixedPlanner(TaskPlanner):
    tasks: list[dict[str, Any]] = Field(default_factory=list)

    def plan(self, goal: str, max_tasks: int = 8) -> list[dict[str, Any]]:
        return self.tasks


class JsonModel(BaseLLM):
    def __init__(self, content: str):
        self.content = content

    def generate(self, messages, tools=None):
        return LLMResponse(content=self.content)


def task(name: str, dependencies=(), **kwargs):
    return {"id": name, "title": name, "description": name,
            "role": "coder", "depends_on": list(dependencies), **kwargs}


class OrchestrationTests(unittest.TestCase):
    def test_plan_rejects_cycles_unknown_dependencies_and_truncation(self):
        invalid = [
            [task("a", ["b"]), task("b", ["a"])],
            [task("a", ["missing"])],
            [task("a"), task("a")],
            [task("a", max_retries=-1)],
            [task("a", acceptance={"type": "output_equals", "value": "x"})],
        ]
        for tasks in invalid:
            with self.subTest(tasks=tasks), self.assertRaises(ValueError):
                validate_tasks(tasks)
        with self.assertRaises(ValueError):
            validate_tasks([task("a"), task("b", ["a"])], max_tasks=1)
        planner = TaskPlanner(llm=JsonModel(json.dumps([task("a"), task("b", ["a"])])))
        self.assertEqual(planner.plan("goal")[1]["depends_on"], ["a"])

    def test_parallel_roots_and_explicit_dependency_output(self):
        barrier = threading.Barrier(2)

        def root(prompt):
            barrier.wait(timeout=3)
            return "evidence:" + prompt

        a = Worker(name="a", role="coder", respond=root)
        b = Worker(name="b", role="coder", respond=root)
        reviewer = Worker(name="review", role="reviewer", respond=lambda prompt: prompt)
        planner = FixedPlanner(tasks=[task("left"), task("right"),
            task("merge", ["left", "right"], role="reviewer")])
        manager = AgentManager(agents=[a, b, reviewer], max_retries=0)
        result = manager.run_goal("combine", planner)
        self.assertTrue(result["execution_success"])
        self.assertIsNone(result["success"], "Unverified text cannot count as accepted success")
        self.assertIn("evidence:left", reviewer.seen[0])
        self.assertIn("evidence:right", reviewer.seen[0])
        self.assertEqual(len(result["results"][2]["dependency_inputs"]), 2)

    def test_worker_is_not_used_concurrently_and_registry_is_ready(self):
        lock = threading.Lock()

        def respond(prompt):
            self.assertTrue(lock.acquire(blocking=False), "same worker executed concurrently")
            try:
                return prompt
            finally:
                lock.release()

        worker = Worker(name="only", role="coder", respond=respond)
        manager = AgentManager(agents=[worker])
        self.assertIs(manager.get("only"), worker)
        result = manager.run_goal("two tasks", FixedPlanner(tasks=[task("a"), task("b")]))
        self.assertTrue(result["execution_success"])
        self.assertEqual(len(worker.seen), 2)
        self.assertEqual(manager.delegate("manager", "only", "delegated"), "delegated")

    def test_failed_acceptance_reassigns_and_injects_feedback(self):
        bad = Worker(name="bad", role="coder", respond=lambda prompt: "incorrect")
        good = Worker(name="good", role="coder", respond=lambda prompt: "42")
        manager = AgentManager(agents=[bad, good], max_retries=1,
            task_evaluator=lambda task, output, agent: {"success": output == "42", "reason": "expected 42"})
        result = manager.run_goal("calculate", FixedPlanner(tasks=[task("sum")]))
        attempts = result["results"][0]["attempts"]
        self.assertEqual([item["agent"] for item in attempts], ["bad", "good"])
        self.assertIn("expected 42", good.seen[0])
        self.assertTrue(result["success"])

    def test_exhausted_failure_blocks_dependents_but_not_independent_tasks(self):
        def respond(prompt):
            if prompt.startswith("bad"):
                raise RuntimeError("intentional error")
            return "ok"

        worker = Worker(name="worker", role="coder", respond=respond)
        manager = AgentManager(agents=[worker], max_retries=1)
        result = manager.run_goal("failure", FixedPlanner(tasks=[
            task("bad"), task("child", ["bad"]), task("grandchild", ["child"]), task("independent")]))
        self.assertEqual([item["status"] for item in result["results"]],
                         ["failed", "blocked", "blocked", "completed"])
        self.assertEqual(len(result["results"][0]["attempts"]), 2)
        self.assertFalse(result["success"])
        self.assertFalse(any(prompt.startswith("child") for prompt in worker.seen))

    def test_unsupported_role_fails_without_arbitrary_fallback(self):
        worker = Worker(name="coder", role="coder", respond=lambda prompt: "wrongly executed")
        result = AgentManager(agents=[worker]).run_goal("research", FixedPlanner(tasks=[
            task("research", role="researcher")]))
        self.assertEqual(result["results"][0]["status"], "failed")
        self.assertEqual(worker.seen, [])

    def test_message_audit_and_session_private_message_isolation(self):
        with tempfile.TemporaryDirectory() as tmp:
            bus = MessageBus(storage_path=Path(tmp) / "messages.jsonl")
            first = ChatSession(participants=["human", "worker"], bus=bus)
            second = ChatSession(participants=["human", "worker"], bus=bus)
            first.direct_message("worker", "human", "private first")
            second.direct_message("worker", "human", "private second")
            self.assertEqual([item["content"] for item in first.transcript()], ["private first"])
            self.assertEqual([item["content"] for item in second.transcript()], ["private second"])
            saved = [json.loads(line) for line in bus.storage_path.read_text(encoding="utf-8").splitlines()]
            self.assertEqual(len(saved), 2)
            self.assertEqual(saved[0]["metadata"]["session_id"], first.session_id)

    def test_planning_action_and_generated_worker_share_validated_components(self):
        plan = {"tasks": [task("a", acceptance=[{"type": "output_equals", "value": "ok"}])]}
        for wrapped in [json.dumps(plan), "```json\n" + json.dumps(plan) + "\n```"]:
            action = TaskPlanning(llm=JsonModel(wrapped), worker_specs=[{"role": "coder"}])
            result = action(TaskPlanningInput(goal="make a plan"))
            self.assertTrue(result.success)
            self.assertEqual(result.result[0]["acceptance"][0]["value"], "ok")
        self.assertFalse(TaskPlanning()(TaskPlanningInput(goal="no model")).success)
        spec = {"name": "generated", "role": "coder", "capabilities": ["coding"], "tools": ["file_tool"]}
        generator = AgentGenerator(llm=JsonModel("```json\n" + json.dumps(spec) + "\n```"))
        with tempfile.TemporaryDirectory() as tmp:
            cfg = Config(llm_config={"llm_type": "MockLLM"}, runtime_dir=tmp, memory_enabled=False)
            generated = generator.generate("worker", config=cfg, allowed_tools=["file_tool"])
            self.assertEqual([tool.name for tool in generated.tools], ["file_tool"])
            self.assertIsNotNone(generated.approval_manager)
            with self.assertRaises(ValueError):
                generator.generate("worker", config=cfg, allowed_tools=[])
            generator.llm = JsonModel(json.dumps({**spec, "llm_config": {"api_key": "untrusted"}}))
            with self.assertRaises(ValueError):
                generator.generate("worker", config=cfg, allowed_tools=["file_tool"])

    def test_attempt_evidence_survives_later_runs_and_review_requires_external_checks(self):
        with tempfile.TemporaryDirectory() as tmp:
            worker = Worker(name="trace", role="coder", workspace=AgentWorkspace(root=Path(tmp)),
                            respond=lambda prompt: prompt)

            def respond(prompt):
                worker.tool_events = [{"tool": "file_tool", "args": {"path": prompt}}]
                return prompt

            worker.respond = respond
            workflow = AgentManager(agents=[worker]).run_goal("trace", FixedPlanner(tasks=[task("a"), task("b")]))
            first = workflow["results"][0]
            self.assertEqual(first["attempts"][0]["tool_events"][0]["args"]["path"], "a")
            self.assertEqual(first["workspace"], str(Path(tmp).resolve()))
            worker.tool_events[0]["args"]["path"] = "later mutation"
            self.assertEqual(workflow["results"][1]["tool_events"][0]["args"]["path"], "b")
            reviewer = WorkflowReviewer()
            self.assertIsNone(reviewer.review(workflow)["success"])
            failed = reviewer.review(workflow, {"verified": True, "success": False, "checks": []})
            self.assertFalse(failed["success"])
            self.assertTrue(any(s["kind"] == "acceptance_failure" for s in failed["suggestions"]))


if __name__ == "__main__":
    unittest.main()
