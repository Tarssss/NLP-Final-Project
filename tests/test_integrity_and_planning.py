from __future__ import annotations

import hashlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import yaml

from evoagentx.actions.task_planning import TaskPlanning, TaskPlanningInput
from evoagentx.agents.action_agent import ActionAgent
from evoagentx.agents.agent_manager import AgentManager
from evoagentx.agents.task_planner import TaskPlanner
from evoagentx.config import Config
from evoagentx.models.base_model import BaseLLM, LLMResponse
from evoagentx.tools.file_import import FileImportTool, MAX_IMPORT_BYTES
from evoagentx.tools.shared_read import READ_CHAR_LIMIT, SharedReadTool


class RecordingModel(BaseLLM):
    def __init__(self, tasks):
        self.tasks = tasks
        self.messages = []

    def generate(self, messages, tools=None):
        self.messages.append(messages)
        return LLMResponse(content=json.dumps(self.tasks))


class ScriptedModel(BaseLLM):
    def __init__(self, responses):
        self.responses = iter(responses)

    def generate(self, messages, tools=None):
        return next(self.responses)


def tool_call(name, **args):
    return LLMResponse(tool_calls=[{"id": "call", "function": {
        "name": name, "arguments": json.dumps(args)}}])


def closeout_plan():
    names = [f"prepare-{n}" for n in range(8)] + ["final-review", "owner-fix", "reverify", "signoff"]
    return [{"id": name, "description": name, "role": "general",
             "depends_on": [names[i - 1]] if i else []} for i, name in enumerate(names)]


class ArtifactIntegrityTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        self.root = self.base / "workspaces"
        self.source = self.root / "dev" / "draft.md"
        self.source.parent.mkdir(parents=True)
        self.source.write_bytes(b"approved v1\r\n")
        self.own = self.root / "release"
        self.own.mkdir()
        self.reader = SharedReadTool(workspaces_root=self.root)
        self.importer = FileImportTool(workspace=self.own, workspaces_root=self.root)

    def tearDown(self):
        self.tmp.cleanup()

    def test_stale_hash_refuses_import_then_reread_and_reimport_recovers(self):
        approved = self.reader(mode="read", agent="dev", path="draft.md").result["sha256"]
        destination = self.own / "package.md"
        destination.write_bytes(b"existing older copy")
        self.source.write_bytes(b"corrected v2\r\n")
        refused = self.importer(agent="dev", path="draft.md", dest="package.md", expected_sha256=approved)
        self.assertFalse(refused.success)
        self.assertEqual(refused.result["error_code"], "canonical_hash_mismatch")
        self.assertFalse(refused.result["imported"])
        self.assertEqual(destination.read_bytes(), b"existing older copy")
        call = refused.result["reread_call"]
        self.assertEqual(call["tool"], "shared_read")
        reread = self.reader(**call["arguments"])
        self.assertTrue(reread.success, reread.error)
        self.assertEqual(reread.result["content"], "corrected v2\r\n")
        copied = self.importer(agent="dev", path="draft.md", dest="package.md",
                               expected_sha256=reread.result["sha256"])
        self.assertTrue(copied.success, copied.error)
        self.assertTrue(copied.result["verified_expected_hash"])
        self.assertEqual(destination.read_bytes(), b"corrected v2\r\n")
        self.assertEqual(copied.result["sha256"], hashlib.sha256(destination.read_bytes()).hexdigest())

    def test_shared_read_rejects_stale_version_without_leaking_accepted_content(self):
        stale = hashlib.sha256(b"old revision").hexdigest()
        result = self.reader(mode="read", agent="dev", path="draft.md", expected_sha256=stale)
        self.assertFalse(result.success)
        self.assertNotIn("content", result.result)
        self.assertTrue(result.result["requires_reverification"])
        self.assertEqual(result.result["actual_sha256"], hashlib.sha256(self.source.read_bytes()).hexdigest())

    def test_content_and_digest_are_from_one_snapshot_when_source_changes(self):
        source = self.source
        original = source.read_bytes()
        real_open = Path.open
        opened = False

        class ChangedOnClose(io.BytesIO):
            def __exit__(self, *args):
                with real_open(source, "wb") as stream:
                    stream.write(b"changed after read")
                return super().__exit__(*args)

        class TextChangedOnClose(io.StringIO):
            def __exit__(self, *args):
                with real_open(source, "wb") as stream:
                    stream.write(b"changed after read")
                return super().__exit__(*args)

        def changing_open(path, mode="r", *args, **kwargs):
            nonlocal opened
            if path == source and mode in {"r", "rb"} and not opened:
                opened = True
                return ChangedOnClose(original) if mode == "rb" else TextChangedOnClose(original.decode())
            return real_open(path, mode, *args, **kwargs)

        with patch.object(Path, "open", changing_open):
            result = self.reader(mode="read", agent="dev", path="draft.md")
        self.assertTrue(result.success, result.error)
        self.assertEqual(result.result["content"].encode(), original)
        self.assertEqual(result.result["sha256"], hashlib.sha256(original).hexdigest())
        self.assertEqual(source.read_bytes(), b"changed after read")

    def test_import_does_not_report_success_if_destination_changes(self):
        from evoagentx.tools import file_import
        real_replace = file_import.os.replace

        def corrupted_replace(source, dest):
            real_replace(source, dest)
            Path(dest).write_bytes(b"interfering writer")

        with patch.object(file_import.os, "replace", corrupted_replace):
            result = self.importer(agent="dev", path="draft.md", dest="package.md")
        self.assertFalse(result.success)
        self.assertEqual(result.result["error_code"], "destination_changed")

    def test_agent_parameter_cannot_escape_root_in_read_list_or_import(self):
        outside = self.base / "outside"
        outside.mkdir()
        (outside / "draft.md").write_text("not shared", encoding="utf-8")
        for agent in ["../outside", "..", str(outside), "dev/../release", r"..\outside", r"C:\outside"]:
            with self.subTest(agent=agent):
                self.assertFalse(self.reader(mode="read", agent=agent, path="draft.md").success)
                self.assertFalse(self.reader(mode="list", agent=agent).success)
                self.assertFalse(self.importer(agent=agent, path="draft.md", dest="leaked.md").success)
        self.assertFalse((self.own / "leaked.md").exists())

    def test_external_workspace_symlink_is_not_a_named_agent(self):
        outside = self.base / "outside"
        outside.mkdir()
        (outside / "draft.md").write_text("not shared", encoding="utf-8")
        alias = self.root / "alias"
        try:
            alias.symlink_to(outside, target_is_directory=True)
        except (OSError, NotImplementedError) as exc:
            self.skipTest(f"Symlink creation unavailable: {exc}")
        self.assertFalse(self.reader(mode="read", agent="alias", path="draft.md").success)
        self.assertFalse(self.importer(agent="alias", path="draft.md", dest="leaked.md").success)
        self.assertNotIn("alias", self.reader(mode="list").result["agents"])

    def test_truncation_hash_is_explicitly_for_complete_bytes(self):
        data = b"a" * (READ_CHAR_LIMIT + 1)
        self.source.write_bytes(data)
        result = self.reader(mode="read", agent="dev", path="draft.md")
        self.assertTrue(result.success)
        self.assertTrue(result.result["truncated"])
        self.assertEqual(result.result["hash_scope"], "complete_file_bytes")
        self.assertEqual(result.result["sha256"], hashlib.sha256(data).hexdigest())
        self.assertEqual(len(result.result["content"]), READ_CHAR_LIMIT)

    def test_invalid_hash_and_oversize_source_do_not_create_destination(self):
        for digest in ["", "abc123", "g" * 64, 123]:
            with self.subTest(digest=digest):
                result = self.importer(agent="dev", path="draft.md", dest="new.md", expected_sha256=digest)
                self.assertFalse(result.success)
        self.source.write_bytes(b"x" * (MAX_IMPORT_BYTES + 1))
        self.assertFalse(self.importer(agent="dev", path="draft.md", dest="new.md").success)
        self.assertFalse((self.own / "new.md").exists())

    def test_agent_cannot_claim_completion_after_unresolved_integrity_failure(self):
        stale = hashlib.sha256(b"old revision").hexdigest()
        agent = ActionAgent(name="release", tools=[self.importer], max_steps=5,
                            llm=ScriptedModel([
                                tool_call("file_import", agent="dev", path="draft.md",
                                          dest="package.md", expected_sha256=stale),
                                LLMResponse(content="Leave this for later; everything is ready.")]))
        attempt = AgentManager(agents=[agent])._attempt({"id": "publish"}, "publish", agent)
        self.assertFalse(attempt["success"])
        self.assertFalse(attempt["runtime_success"])
        result = json.loads(attempt["output"])
        self.assertEqual(result["status"], "blocked")
        self.assertIn("Leave this for later", result["summary"])
        self.assertEqual(agent.last_run_status, "blocked")
        self.assertFalse(agent.last_run_success)
        self.assertFalse(agent.tool_events[0]["result"]["success"])

    def test_agent_only_clears_failed_import_after_pinned_success(self):
        stale = hashlib.sha256(b"old revision").hexdigest()
        current = hashlib.sha256(self.source.read_bytes()).hexdigest()
        for pinned in (False, True):
            with self.subTest(pinned=pinned):
                import_args = {"agent": "dev", "path": "draft.md", "dest": "package.md"}
                if pinned:
                    import_args["expected_sha256"] = current
                agent = ActionAgent(name="release", tools=[self.importer, self.reader], max_steps=6,
                                    llm=ScriptedModel([
                                        tool_call("file_import", agent="dev", path="draft.md",
                                                  dest="package.md", expected_sha256=stale),
                                        tool_call("shared_read", mode="read", agent="dev", path="draft.md",
                                                  expected_sha256=current),
                                        tool_call("file_import", **import_args),
                                        LLMResponse(content="Verified snapshot imported.")]))
                output = agent.run("publish")
                self.assertEqual(agent.last_run_success, pinned)
                if pinned:
                    self.assertEqual(output, "Verified snapshot imported.")
                    self.assertEqual(agent.unresolved_integrity_errors, [])
                else:
                    self.assertEqual(json.loads(output)["status"], "blocked")


class PlanningBudgetTests(unittest.TestCase):
    def test_default_budget_accepts_twelve_task_final_repair_chain(self):
        model = RecordingModel(closeout_plan())
        planner = TaskPlanner(llm=model)
        tasks = planner.plan("Build and validate a deliverable")
        self.assertEqual(len(tasks), 12)
        self.assertEqual([task["id"] for task in tasks[-4:]],
                         ["final-review", "owner-fix", "reverify", "signoff"])
        self.assertEqual(tasks[-1]["depends_on"], ["reverify"])
        prompt = model.messages[0][0]["content"]
        self.assertIn("14", prompt)
        self.assertIn("canonical_revision", prompt)
        self.assertIn("conditional", prompt)
        self.assertIn("expected_sha256", prompt)

    def test_explicit_budget_is_enforced_without_truncating_dependency_chain(self):
        model = RecordingModel(closeout_plan())
        planner = TaskPlanner(llm=model, max_tasks=12)
        self.assertEqual(len(planner.plan("goal")), 12)
        with self.assertRaises(ValueError):
            planner.plan("goal", max_tasks=10)
        self.assertIn("10", model.messages[-1][1]["content"])
        for budget in [0, 101, True, 1.5]:
            with self.subTest(budget=budget), self.assertRaises(ValueError):
                planner.plan("goal", max_tasks=budget)

    def test_config_and_planning_action_share_fourteen_task_default(self):
        project = Path(__file__).resolve().parents[1]
        cfg = Config.model_validate(yaml.safe_load((project / "configs/default.yaml").read_text(encoding="utf-8")))
        self.assertEqual(cfg.max_tasks, TaskPlanner().max_tasks)
        self.assertEqual(TaskPlanningInput(goal="goal").max_tasks, cfg.max_tasks)
        action = TaskPlanning(llm=RecordingModel(closeout_plan()))
        result = action(TaskPlanningInput(goal="goal"))
        self.assertTrue(result.success, result.error)
        self.assertEqual(len(result.result), 12)


if __name__ == "__main__":
    unittest.main()
