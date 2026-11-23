from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import hashlib
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch

from evoagentx.tools import canonical_revision as module
from evoagentx.tools.canonical_revision import (
    CanonicalRevisionTool, RevisionAwareFileImportTool, RevisionAwareFileTool, artifact_lock,
)


class CanonicalRevisionTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "workspaces"
        self.store = Path(self.temp.name) / "canonical_revisions"
        for name in ("dev", "qa"):
            (self.root / name).mkdir(parents=True)
        self.source = self.root / "dev" / "server.py"
        self.original = b"def answer():\n    return 41\n"
        self.source.write_bytes(self.original)
        self.digest = hashlib.sha256(self.original).hexdigest()
        common = dict(team_members=["dev", "qa"], workspaces_root=self.root, revision_store=self.store)
        self.dev = CanonicalRevisionTool(actor="dev", **common)
        self.qa = CanonicalRevisionTool(actor="qa", **common)
        self.file = RevisionAwareFileTool(workspace=self.root / "dev", revision_store=self.store)
        self.importer = RevisionAwareFileImportTool(
            workspace=self.root / "dev", workspaces_root=self.root, revision_store=self.store)

    def propose(self, **overrides):
        args = dict(mode="propose", owner="dev", path="server.py", expected_sha256=self.digest,
                    old="return 41", new="return 42", reason="Correct the answer")
        args.update(overrides)
        return self.qa(**args)

    def test_apply_supersedes_other_pending_proposals_for_same_path(self):
        """apply 成功后同 owner+path 的其余 pending 提案自动 superseded，不同 path 不受影响。"""
        first = self.propose(old="return 41", new="return 42", reason="fix A")
        second = self.propose(old="return 41", new="return 43", reason="fix B (conflicting)")
        self.assertTrue(first.success and second.success)
        (self.root / "dev" / "notes.md").write_bytes(b"notes\n")
        notes_digest = hashlib.sha256((self.root / "dev" / "notes.md").read_bytes()).hexdigest()
        other = self.propose(path="notes.md", expected_sha256=notes_digest,
                             old="notes", new="notes v2", reason="unrelated path")
        self.assertTrue(other.success, other.error)
        applied = self.dev(mode="apply", revision_id=first.result["revision_id"])
        self.assertTrue(applied.success, applied.error)
        self.assertEqual(applied.result["superseded_pending"], [second.result["revision_id"]])
        self.assertEqual(self.dev(mode="read", revision_id=second.result["revision_id"]).result["status"],
                         "superseded")
        self.assertEqual(
            self.dev(mode="read", revision_id=other.result["revision_id"]).result["status"],
            "pending")  # 不同 path 的提案不受影响

    def test_proposal_is_non_mutating_and_only_owner_can_apply(self):
        proposal = self.propose()
        self.assertTrue(proposal.success, proposal.error)
        rid = proposal.result["revision_id"]
        self.assertEqual(self.source.read_bytes(), self.original)
        self.assertFalse(self.qa(mode="apply", revision_id=rid).success)
        applied = self.dev(mode="apply", revision_id=rid)
        self.assertTrue(applied.success, applied.error)
        self.assertIn(b"return 42", self.source.read_bytes())
        self.assertEqual(applied.result["proposed_by"], "qa")
        self.assertEqual(applied.result["applied_by"], "dev")
        self.assertEqual(applied.result["before_sha256"], self.digest)
        self.assertEqual(applied.result["after_sha256"], hashlib.sha256(self.source.read_bytes()).hexdigest())
        self.assertEqual(applied.result["revision_version"], 1)
        self.assertFalse(self.dev(mode="apply", revision_id=rid).success)
        self.assertEqual(self.dev(mode="read", revision_id=rid).result["status"], "applied")

    def test_versions_track_subsequent_owner_revisions(self):
        first = self.propose().result
        done = self.dev(mode="apply", revision_id=first["revision_id"])
        second = self.propose(old="return 42", new="return 43", expected_sha256=done.result["after_sha256"])
        applied = self.dev(mode="apply", revision_id=second.result["revision_id"])
        self.assertEqual(applied.result["revision_version"], 2)
        self.assertEqual(len(self.dev(mode="list").result["revisions"]), 2)

    def test_stale_proposal_and_changed_original_are_not_overwritten(self):
        self.assertFalse(self.propose(expected_sha256="0" * 64).success)
        proposal = self.propose().result
        changed = self.file(mode="write", path="server.py", content="owner made a newer edit\n")
        self.assertTrue(changed.success)
        applied = self.dev(mode="apply", revision_id=proposal["revision_id"])
        self.assertFalse(applied.success)
        self.assertIn("Stale", applied.error)
        self.assertEqual(self.source.read_text(), "owner made a newer edit\n")

    def test_file_tool_and_import_share_revision_lock(self):
        proposal = self.propose().result
        (self.root / "qa" / "replacement.py").write_text("other", encoding="utf-8")
        with artifact_lock(self.store, self.source):
            self.assertFalse(self.file(mode="write", path="server.py", content="wrong").success)
            self.assertFalse(self.importer(agent="qa", path="replacement.py", dest="server.py").success)
            self.assertFalse(self.dev(mode="apply", revision_id=proposal["revision_id"]).success)
            self.assertEqual(self.source.read_bytes(), self.original)
        self.assertTrue(self.dev(mode="apply", revision_id=proposal["revision_id"]).success)

    def test_concurrent_requests_cannot_lose_an_update(self):
        ids = [self.propose(new=f"return {value}").result["revision_id"] for value in (42, 43)]
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(lambda rid: self.dev(mode="apply", revision_id=rid), ids))
        self.assertEqual(sum(r.success for r in results), 1)
        successful = next(r.result for r in results if r.success)
        self.assertEqual(hashlib.sha256(self.source.read_bytes()).hexdigest(), successful["after_sha256"])

    def test_paths_members_and_request_ids_are_bounded(self):
        for relative in ("../qa/file.txt", "a/../../file.txt", "/tmp/file.txt", "C:\\x",
                         "..\\qa\\x", "server.py:stream", "server.py.", "server.py ", "NUL"):
            with self.subTest(relative=relative):
                self.assertFalse(self.propose(path=relative).success)
        for owner in ("../dev", "dev/../qa", "absent", "/dev", "C:\\dev"):
            with self.subTest(owner=owner):
                self.assertFalse(self.propose(owner=owner).success)
        self.assertFalse(self.propose(path="new.py").success)
        self.assertFalse(self.propose(path=".").success)
        self.assertFalse(self.dev(mode="read", revision_id="../outside").success)
        self.assertEqual(self.source.read_bytes(), self.original)

    def test_replacement_requires_unique_nonempty_bounded_text(self):
        for overrides in ({"old": ""}, {"old": "missing"}, {"new": "return 41"},
                          {"old": "r"}, {"new": "x" * 100001}, {"new": "\x00"},
                          {"reason": ""}, {"expected_sha256": "123"}):
            with self.subTest(overrides=str(overrides)[:100]):
                self.assertFalse(self.propose(**overrides).success)

    def test_binary_and_oversize_original_are_rejected(self):
        for content in (b"\x00bad", b"\xff", b"x" * 500001):
            self.source.write_bytes(content)
            self.assertFalse(self.propose(expected_sha256=hashlib.sha256(content).hexdigest()).success)

    def test_hardlinked_canonical_target_is_rejected(self):
        import os
        linked = self.root / "qa" / "linked.py"
        try:
            os.link(self.source, linked)
        except OSError as exc:
            self.skipTest(str(exc))
        self.assertFalse(self.propose().success)

    def test_symlink_target_is_rejected(self):
        link = self.root / "dev" / "linked.py"
        try:
            link.symlink_to(self.source)
        except OSError as exc:
            self.skipTest(str(exc))
        self.assertFalse(self.propose(path="linked.py").success)

    def test_recover_prepared_revision_after_commit_record_failure(self):
        rid = self.propose().result["revision_id"]
        real_save = module._save

        def fail_after_commit(path, record):
            if record.get("status") == "applied":
                raise OSError("simulated audit storage interruption")
            return real_save(path, record)

        with patch.object(module, "_save", side_effect=fail_after_commit):
            interrupted = self.dev(mode="apply", revision_id=rid)
        self.assertFalse(interrupted.success)
        self.assertEqual(self.dev(mode="read", revision_id=rid).result["status"], "applying")
        self.assertIn(b"return 42", self.source.read_bytes())
        recovered = self.dev(mode="apply", revision_id=rid)
        self.assertTrue(recovered.success, recovered.error)
        self.assertEqual(recovered.result["revision_version"], 1)


class CanonicalRevisionMountTest(unittest.TestCase):
    def test_config_respects_manager_and_generated_tool_boundaries(self):
        from evoagentx.config import Config
        with tempfile.TemporaryDirectory() as tmp:
            cfg = Config(llm_config={"llm_type": "MockLLM"}, runtime_dir=tmp, memory_enabled=False,
                         agents=[{"name": "manager", "role": "manager", "tools": []},
                                 {"name": "worker", "role": "dev", "tools": ["file_tool", "canonical_revision"]},
                                 {"name": "generated", "role": "dev", "tools": ["file_tool"],
                                  "shared_read": False, "browser_check": False,
                                  "file_import": False, "ask_user": False,
                                  "signoff": False},
                                 {"name": "optout", "role": "dev", "tools": ["file_tool"],
                                  "canonical_revision": False}])
            by_name = {a.name: a for a in cfg.build_agents()}
            self.assertIn("canonical_revision", [t.name for t in by_name["worker"].tools])
            self.assertNotIn("canonical_revision", [t.name for t in by_name["manager"].tools])
            self.assertEqual([t.name for t in by_name["generated"].tools], ["file_tool"])
            self.assertNotIn("canonical_revision", [t.name for t in by_name["optout"].tools])

    def test_actual_mid_test_builder_mounts_owner_revision_route(self):
        """Use the driver's real role parsing/build_config path, no model call."""
        project = Path(__file__).resolve().parents[1]
        spec = importlib.util.spec_from_file_location("canonical_revision_mid_driver", project / "scripts/run_mid_test.py")
        driver = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(driver)
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            scenario = base / driver.SCENARIO_DIRS["scenario_1_software_engineering"]
            scenario.mkdir()
            fixture = "\n".join(f"## {role} ({role})\n```text\nRole {role}.\n```\n"
                                for role in ("lead", "dev", "qa", "release"))
            (scenario / "01_role_initialization.md").write_text(fixture, encoding="utf-8")
            args = SimpleNamespace(no_search=True, timeout=1, temperature=0, max_tokens=100,
                                   no_memory=True, max_workers=1)
            with patch.object(driver, "MID_TEST_DIR", base):
                cfg = driver.build_config("scenario_1_software_engineering", base / "out", args)
            cfg.llm_config = {"llm_type": "MockLLM"}
            cfg._root = project
            agents = {a.name: a for a in cfg.build_agents()}
            self.assertEqual(set(agents), {"lead", "dev", "qa", "release"})
            for agent in agents.values():
                self.assertIn("canonical_revision", [t.name for t in agent.tools])
                self.assertIn("canonical-revision-routing", agent.skill_texts)
            tools = {name: {t.name: t for t in agent.tools} for name, agent in agents.items()}
            made = tools["dev"]["file_tool"](mode="write", path="server.py", content="answer = 41\n")
            proposal = tools["qa"]["canonical_revision"](
                mode="propose", owner="dev", path="server.py", expected_sha256=made.result["sha256"],
                old="41", new="42", reason="Fix reviewed original")
            self.assertTrue(proposal.success, proposal.error)
            applied = tools["dev"]["canonical_revision"](mode="apply", revision_id=proposal.result["revision_id"])
            self.assertTrue(applied.success, applied.error)
            self.assertEqual(agents["dev"].workspace.read_text("server.py"), "answer = 42\n")
            self.assertFalse((agents["qa"].workspace.root / "server.py").exists())


if __name__ == "__main__":
    unittest.main()
