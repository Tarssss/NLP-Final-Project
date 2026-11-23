from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from evoagentx.agents.agent import Agent
from evoagentx.config import Config
from evoagentx.memory import LongTermMemory, MemoryManager
from evoagentx.skills import Skill, SkillLibrary

SKILLS_DIR = Path(__file__).resolve().parent.parent / "configs" / "skills"


def write_skill(directory: Path, filename: str, text: str) -> None:
    (directory / filename).write_text(text, encoding="utf-8")


VALID_SKILL = """---
name: sample-skill
roles: [dev]
capabilities: [testing]
description: sample pipeline
priority: 5
---

1. do the first step.
2. verify with evidence.
"""


class SkillLibraryTest(unittest.TestCase):
    def test_loads_real_seed_skills(self) -> None:
        library = SkillLibrary.from_directory(SKILLS_DIR)
        names = {skill.name for skill in library.skills}
        expected = {"tool-failure-discipline", "step-budget-discipline", "artifact-handoff",
                    "dev-coding-pipeline", "qa-testing-pipeline", "review-close-loop",
                    "release-packaging", "newsroom-pipeline", "investment-analysis-pipeline",
                    "requirements-confirmation-discipline", "api-contract-test-discipline",
                    "canonical-copy-verification", "runtime-environment-facts",
                    "canonical-revision-routing", "signoff-discipline"}
        self.assertEqual(names, expected)
        # README.md 是编写指南，不算技能
        self.assertNotIn("README", names)

    def test_seed_skills_fully_injected_without_truncation(self) -> None:
        """保证任务可以读取：技能文本完整注入，不因预算被截断。"""
        library = SkillLibrary.from_directory(SKILLS_DIR)
        qa_text = library.render_for("qa", ["testing", "review"])
        self.assertIn("api-contract-test-discipline", qa_text)
        self.assertIn("canonical-copy-verification", qa_text)
        self.assertIn("端点测试矩阵", qa_text)
        self.assertIn("哈希比对", qa_text)
        self.assertNotIn("（截断）", qa_text)
        self.assertLessEqual(len(qa_text), library.max_chars)
        for role, caps in (("dev", ["coding"]), ("release", ["release"]),
                           ("lead", ["coordination", "review"])):
            text = library.render_for(role, caps)
            self.assertNotIn("（截断）", text, f"{role} 的技能注入被截断")
            self.assertLessEqual(len(text), library.max_chars)

    def test_parse_rejects_malformed_skills(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_skill(root, "a-no-name.md", "---\ndescription: x\n---\nbody")
            write_skill(root, "b-no-scope.md", "---\nname: b\n---\nbody")
            write_skill(root, "c-empty-body.md", "---\nname: c\nroles: [dev]\n---\n")
            write_skill(root, "d-bad-frontmatter.md", "no frontmatter here")
            write_skill(root, "e-bad-type.md", "---\nname: e\nroles: dev\n---\nbody")
            with self.assertRaises(ValueError) as ctx:
                SkillLibrary.from_directory(root)
            message = str(ctx.exception)
            for fragment in ("a-no-name.md", "b-no-scope.md", "c-empty-body.md",
                             "d-bad-frontmatter.md", "e-bad-type.md"):
                self.assertIn(fragment, message)

    def test_parse_rejects_duplicate_names(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for filename in ("one.md", "two.md"):
                write_skill(root, filename, VALID_SKILL)
            with self.assertRaises(ValueError) as ctx:
                SkillLibrary.from_directory(root)
            self.assertIn("技能名重复", str(ctx.exception))

    def test_missing_directory_raises(self) -> None:
        with self.assertRaises(ValueError):
            SkillLibrary.from_directory(Path("definitely/missing/skills"))

    def test_matching_by_role_capability_and_wildcard(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_skill(root, "wildcard.md", VALID_SKILL.replace(
                "roles: [dev]", 'roles: ["*"]').replace("sample-skill", "wildcard-skill"))
            write_skill(root, "by-role.md", VALID_SKILL.replace("name: sample-skill", "name: by-role"))
            write_skill(root, "by-cap.md", VALID_SKILL.replace(
                "roles: [dev]", "roles: [editor]").replace("name: sample-skill", "name: by-cap"))
            library = SkillLibrary.from_directory(root)
            # dev 命中 wildcard + by-role(role) + by-cap(capabilities: testing)；priority 5 相同按名排序
            matched = [skill.name for skill in library.for_agent("dev", ["testing"])]
            self.assertEqual(matched, ["by-cap", "by-role", "wildcard-skill"])
            # editor 只命中 wildcard（其 capabilities 不含 testing、role 不同）
            editor = [skill.name for skill in library.for_agent("chief_editor", ["writing"])]
            self.assertEqual(editor, ["wildcard-skill"])
            # capability 路径：角色不是 dev 但有 testing 能力
            tester = [skill.name for skill in library.for_agent("reviewer", ["testing"])]
            self.assertIn("by-cap", tester)

    def test_render_budget_and_empty_result(self) -> None:
        library = SkillLibrary(skills=[])
        self.assertEqual(library.render_for("dev", []), "")
        filled = SkillLibrary(skills=[Skill(name="long-skill", roles=["*"], body="x" * 200)])
        text = filled.render_for("dev", [])
        self.assertIn("long-skill", text)
        trimmed = SkillLibrary(per_skill_chars=50, skills=filled.skills).render_for("dev", [])
        self.assertIn("截断", trimmed)
        # 正文被截到 per_skill_chars：恰好 50 个 x，不会出现第 51 个
        self.assertIn("x" * 50, trimmed)
        self.assertNotIn("x" * 51, trimmed)


class SkillInjectionTest(unittest.TestCase):
    def _agent(self, skill_texts: str = "", with_memory: bool = False) -> Agent:
        kwargs: dict = {"name": "worker", "role": "dev", "skill_texts": skill_texts}
        if with_memory:
            memory = LongTermMemory(storage_path=Path(tempfile.mkdtemp()) / "m.jsonl")
            memory.add({"task": "dev pipeline", "output": "e" * 900, "success": True,
                        "kind": "reflection", "verified": True, "lessons": ["reuse carefully"]})
            kwargs.update(memory_manager=MemoryManager(long_term=memory),
                          long_term_memory=memory, use_long_term_memory=True)
        return Agent(**kwargs)

    def test_skill_section_between_system_prompt_and_memory(self) -> None:
        agent = self._agent(skill_texts="1. follow the pipeline", with_memory=True)
        agent.system_prompt = "You are a dev."
        messages = agent.build_messages("build feature")
        roles = [message["role"] for message in messages]
        self.assertEqual(roles, ["system", "system", "system", "user"])
        self.assertIn("角色技能 SOP", messages[1]["content"])
        self.assertIn("1. follow the pipeline", messages[1]["content"])
        self.assertIn("Historical records", messages[2]["content"])

    def test_no_skill_section_when_empty(self) -> None:
        agent = self._agent()
        messages = agent.build_messages("task")
        self.assertEqual([message["role"] for message in messages], ["user"])

    def test_memory_injection_is_bounded(self) -> None:
        agent = self._agent(with_memory=True)
        messages = agent.build_messages("dev pipeline")
        memory_message = next(m["content"] for m in messages
                              if m["content"].startswith("Historical records"))
        self.assertLess(len(memory_message), 6000)  # ContextManager 预算生效
        self.assertIn("reuse carefully", memory_message)


class RuntimeFailureMemoryTest(unittest.TestCase):
    def test_runtime_failure_recorded_retrievable_and_not_in_playbook(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            manager = MemoryManager(long_term=LongTermMemory(storage_path=Path(tmp) / "m.jsonl"))
            record = manager.record_runtime_failure("ui test task", "qa", "RuntimeError: max steps")
            self.assertIsNotNone(record)
            self.assertEqual(record["kind"], "runtime_failure")
            self.assertIs(record["verified"], False)
            self.assertIn("max steps", record["lessons"][0])
            hits = manager.retrieve("ui test task max steps", limit=3)
            self.assertTrue(any(hit.get("kind") == "runtime_failure" for hit in hits))
            self.assertEqual(manager.playbook(), [])  # 不进入已验证 playbook

    def test_record_without_long_term_memory_is_noop(self) -> None:
        self.assertIsNone(MemoryManager().record_runtime_failure("task", "agent", "error"))


class ConfigIntegrationTest(unittest.TestCase):
    def test_build_agents_injects_matching_skills(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg = Config(llm_config={"llm_type": "MockLLM"}, runtime_dir=str(Path(tmp) / "runtime"),
                         skills_dir=str(SKILLS_DIR), agents=[
                             {"name": "builder", "role": "dev", "capabilities": ["coding", "file_ops"]},
                             {"name": "auditor", "role": "reviewer", "capabilities": ["review"]},
                         ])
            agents = {agent.name: agent for agent in cfg.build_agents()}
            self.assertIn("tool-failure-discipline", agents["builder"].skill_texts)
            self.assertIn("dev-coding-pipeline", agents["builder"].skill_texts)
            self.assertNotIn("newsroom-pipeline", agents["builder"].skill_texts)
            self.assertIn("review-close-loop", agents["auditor"].skill_texts)

    def test_skills_disabled_keeps_prompt_clean(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg = Config(llm_config={"llm_type": "MockLLM"}, runtime_dir=str(Path(tmp) / "runtime"),
                         skills_enabled=False, skills_dir=str(SKILLS_DIR),
                         agents=[{"name": "builder", "role": "dev", "capabilities": ["coding"]}])
            agent = cfg.build_agents()[0]
            self.assertEqual(agent.skill_texts, "")

    def test_missing_skills_directory_is_tolerated(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg = Config(llm_config={"llm_type": "MockLLM"}, runtime_dir=str(Path(tmp) / "runtime"),
                         skills_dir=str(Path(tmp) / "absent"), agents=[
                             {"name": "builder", "role": "dev", "capabilities": ["coding"]}])
            agent = cfg.build_agents()[0]
            self.assertEqual(agent.skill_texts, "")


if __name__ == "__main__":
    unittest.main()
