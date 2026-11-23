from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from evoagentx.config import Config
from evoagentx.tools.signoff import SignoffTool


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class SignoffToolTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name) / "workspaces"
        (root / "dev").mkdir(parents=True)
        (root / "dev" / "slides.html").write_text("<html>ok</html>", encoding="utf-8")
        (root / "qa").mkdir(parents=True)
        (root / "qa" / "review.md").write_text("review ok", encoding="utf-8")
        self.own = root / "fund_manager"
        self.own.mkdir()
        self.tool = SignoffTool(agent_name="fund_manager", workspace=self.own,
                                workspaces_root=root)
        self.root = root

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def _deliverables(self, with_hash: bool = True) -> list[dict]:
        items = [
            {"owner": "dev", "path": "slides.html"},
            {"owner": "qa", "path": "review.md"},
        ]
        if with_hash:
            for item in items:
                item["expected_sha256"] = sha(self.root / item["owner"] / item["path"])
        return items

    def test_happy_path_writes_checklist_record(self) -> None:
        result = self.tool(deliverables=self._deliverables(), status="approved",
                           findings="all checks passed", record_path="signoff.md")
        self.assertTrue(result.success, result.error)
        self.assertEqual(result.result["status"], "approved")
        record = Path(result.result["record_path"])
        text = record.read_text(encoding="utf-8")
        self.assertIn("对象核对表", text)
        self.assertIn("slides.html", text)
        self.assertIn("approved", text)
        self.assertIn("清单外的文件不属于本次签发范围", text)
        self.assertTrue(record.stat().st_size > 0)

    def test_approved_refused_on_hash_mismatch(self) -> None:
        items = self._deliverables()
        items[0]["expected_sha256"] = "f" * 64  # 错误的期望哈希
        failed = self.tool(deliverables=items, status="approved", findings="x")
        self.assertFalse(failed.success)
        self.assertIn("禁止 approved", failed.error)
        self.assertIn("哈希失配", failed.error)

    def test_conditional_allowed_with_mismatch_but_recorded(self) -> None:
        items = self._deliverables()
        items[1]["expected_sha256"] = "0" * 64
        result = self.tool(deliverables=items, status="conditional",
                           findings="one stale object")
        self.assertTrue(result.success)
        self.assertEqual(result.result["status"], "conditional")
        self.assertTrue(result.result["mismatches"])

    def test_missing_object_blocks_approved(self) -> None:
        result = self.tool(deliverables=[{"owner": "dev", "path": "ghost.html"}],
                           status="approved", findings="x")
        self.assertFalse(result.success)
        self.assertIn("文件不存在", failed_msg := result.error)

    def test_empty_and_duplicate_deliverables_rejected(self) -> None:
        empty = self.tool(deliverables=[], status="approved", findings="")
        self.assertFalse(empty.success)
        self.assertIn("空清单", empty.error)
        dup = self.tool(deliverables=[{"owner": "dev", "path": "slides.html"},
                                      {"owner": "dev", "path": "slides.html"}],
                        status="approved", findings="")
        self.assertFalse(dup.success)
        self.assertIn("重复", dup.error)

    def test_invalid_status_rejected(self) -> None:
        failed = self.tool(deliverables=self._deliverables(), status="published", findings="")
        self.assertFalse(failed.success)
        self.assertIn("status", failed.error)


class PackagingFinalCheckTest(unittest.TestCase):
    """打包终检：local_path 三方核对（导入时哈希 = 正本当前哈希 = 包内副本哈希）。"""

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name) / "workspaces"
        (root / "dev").mkdir(parents=True)
        self.own = root / "release"
        self.own.mkdir()
        # dev 正本：当前版（修复后）
        (root / "dev" / "index.html").write_text("<html>fixed</html>", encoding="utf-8")
        self.fixed_hash = sha(root / "dev" / "index.html")
        self.tool = SignoffTool(agent_name="release", workspace=self.own,
                                workspaces_root=root)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def _import_stale_copy(self) -> None:
        """模拟：打包发生在修复前，包内副本是旧版。"""
        (self.own / "final_package").mkdir(parents=True, exist_ok=True)
        (self.own / "final_package" / "index.html").write_text("<html>old</html>", encoding="utf-8")

    def test_stale_packaged_copy_blocks_approved(self) -> None:
        self._import_stale_copy()
        result = self.tool(deliverables=[{"owner": "dev", "path": "index.html",
                                          "expected_sha256": self.fixed_hash,
                                          "local_path": "final_package/index.html"}],
                           status="approved", findings="try to ship stale")
        self.assertFalse(result.success)
        self.assertIn("禁止 approved", result.error)
        self.assertIn("重新导入", result.error)

    def test_fresh_packaged_copy_passes_approved(self) -> None:
        self.own.joinpath("final_package").mkdir(parents=True, exist_ok=True)
        (self.own / "final_package" / "index.html").write_text("<html>fixed</html>", encoding="utf-8")
        result = self.tool(deliverables=[{"owner": "dev", "path": "index.html",
                                          "expected_sha256": self.fixed_hash,
                                          "local_path": "final_package/index.html"}],
                           status="approved", findings="fresh copy verified")
        self.assertTrue(result.success, result.error)
        self.assertEqual(result.result["status"], "approved")
        record = Path(result.result["record_path"]).read_text(encoding="utf-8")
        self.assertIn("包内副本", record)

    def test_missing_packaged_copy_blocks_approved(self) -> None:
        result = self.tool(deliverables=[{"owner": "dev", "path": "index.html",
                                          "local_path": "final_package/index.html"}],
                           status="approved", findings="never imported")
        self.assertFalse(result.success)
        self.assertIn("包内副本不存在", result.error)


class SignoffMountPolicyTest(unittest.TestCase):
    def test_signoff_only_when_explicitly_declared(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg = Config(llm_config={"llm_type": "MockLLM"}, runtime_dir=str(Path(tmp) / "rt"),
                         agents=[{"name": "manager", "role": "manager", "tools": []},
                                 {"name": "worker", "role": "coder", "capabilities": ["coding"],
                                  "tools": ["file_tool", "signoff"]}])
            by_name = {agent.name: agent for agent in cfg.build_agents()}
            self.assertIn("signoff", [t.name for t in by_name["worker"].tools])
            self.assertEqual([t.name for t in by_name["manager"].tools], [])


if __name__ == "__main__":
    unittest.main()
