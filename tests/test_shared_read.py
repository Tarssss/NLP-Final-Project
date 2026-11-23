from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from evoagentx.tools.browser_check import BrowserCheckTool
from evoagentx.tools.shared_read import READ_CHAR_LIMIT, SharedReadTool


def make_workspaces(root: Path) -> None:
    (root / "dev").mkdir(parents=True)
    (root / "dev" / "server.py").write_text("print('server')", encoding="utf-8")
    (root / "dev" / "static").mkdir()
    (root / "dev" / "static" / "index.html").write_text("<html></html>", encoding="utf-8")
    (root / "qa").mkdir()
    (root / "qa" / "defects.md").write_text("BUG-01: high", encoding="utf-8")
    (root / "qa" / "__pycache__").mkdir()
    (root / "qa" / "__pycache__" / "junk.pyc").write_text("binary", encoding="utf-8")


class SharedReadToolTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "workspaces"
        make_workspaces(self.root)
        self.tool = SharedReadTool(workspaces_root=self.root)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_list_all_agents_and_filter_pycache(self) -> None:
        result = self.tool(mode="list")
        self.assertTrue(result.success)
        self.assertEqual(result.result["agents"]["dev"], ["server.py", "static/index.html"])
        self.assertEqual(result.result["agents"]["qa"], ["defects.md"])  # __pycache__ 不出现

    def test_list_single_agent_and_unknown_agent(self) -> None:
        single = self.tool(mode="list", agent="qa")
        self.assertEqual(list(single.result["agents"]), ["qa"])
        failed = self.tool(mode="list", agent="nobody")
        self.assertFalse(failed.success)
        self.assertIn("不存在的工作区", failed.error)

    def test_read_returns_upstream_source(self) -> None:
        result = self.tool(mode="read", agent="dev", path="server.py")
        self.assertTrue(result.success)
        self.assertEqual(result.result["content"], "print('server')")
        self.assertEqual(result.result["agent"], "dev")

    def test_read_rejects_missing_and_traversal(self) -> None:
        missing = self.tool(mode="read", agent="dev", path="ghost.txt")
        self.assertFalse(missing.success)
        self.assertIn("文件不存在", missing.error)
        traversal = self.tool(mode="read", agent="qa", path="../dev/server.py")
        self.assertFalse(traversal.success)
        self.assertIn("越界", traversal.error)

    def test_read_truncates_large_files(self) -> None:
        (self.root / "qa" / "big.md").write_text("x" * (READ_CHAR_LIMIT + 500), encoding="utf-8")
        result = self.tool(mode="read", agent="qa", path="big.md")
        self.assertTrue(result.success)
        self.assertEqual(len(result.result["content"]), READ_CHAR_LIMIT)
        self.assertIn("截断", result.result["note"])

    def test_no_write_mode_and_invalid_inputs(self) -> None:
        failed = self.tool(mode="write")
        self.assertFalse(failed.success)
        self.assertIn("无写入", failed.error)
        missing_args = self.tool(mode="read", agent="dev")
        self.assertFalse(missing_args.success)
        self.assertIn("path", missing_args.error)


class SharedReadMountPolicyTest(unittest.TestCase):
    """白名单权威语义：tools 列表即最终工具集；跨工作区工具须显式声明授权范围。"""

    def test_explicit_declaration_grants_and_manager_boundary(self) -> None:
        from evoagentx.config import Config

        with tempfile.TemporaryDirectory() as tmp:
            cfg = Config(llm_config={"llm_type": "MockLLM"}, runtime_dir=str(Path(tmp) / "rt"),
                         agents=[{"name": "manager", "role": "manager", "tools": []},
                                 {"name": "reviewer", "role": "qa", "capabilities": ["testing"],
                                  "tools": ["file_tool", "shared_read", "signoff", "browser_check"],
                                  "shared_read_grants": ["producer"]},
                                 {"name": "producer", "role": "coder", "capabilities": ["coding"],
                                  "tools": ["file_tool", "python_interpreter"]}])
            by_name = {agent.name: agent for agent in cfg.build_agents()}
            self.assertEqual([t.name for t in by_name["manager"].tools], [])
            self.assertIn("shared_read", [t.name for t in by_name["reviewer"].tools])
            self.assertIn("signoff", [t.name for t in by_name["reviewer"].tools])
            reviewer = next(t for t in by_name["reviewer"].tools if t.name == "shared_read")
            self.assertEqual(reviewer.allowed_owners, ["producer"])
            self.assertNotIn("shared_read", [t.name for t in by_name["producer"].tools])
            self.assertNotIn("signoff", [t.name for t in by_name["producer"].tools])

    def test_shared_read_without_grants_is_a_config_error(self) -> None:
        from evoagentx.config import Config

        with tempfile.TemporaryDirectory() as tmp:
            cfg = Config(llm_config={"llm_type": "MockLLM"}, runtime_dir=str(Path(tmp) / "rt"),
                         agents=[{"name": "worker", "role": "qa", "capabilities": ["testing"],
                                  "tools": ["file_tool", "shared_read"]}])
            with self.assertRaises(ValueError) as ctx:
                cfg.build_agents()
            self.assertIn("shared_read_grants", str(ctx.exception))


class BrowserCheckToolTest(unittest.TestCase):
    def test_real_render_screenshot_and_console(self) -> None:
        try:
            import playwright  # noqa: F401
        except ImportError:
            self.skipTest("playwright 未安装")
        with tempfile.TemporaryDirectory() as tmp:
            page = Path(tmp) / "page.html"
            page.write_text("<!DOCTYPE html><html><head><title>T</title></head><body>"
                            "<button onclick=\"document.getElementById('n').textContent='ok'\">go</button>"
                            "<div id='n'></div><script>localStorage.setItem('k','v');</script></body></html>",
                            encoding="utf-8")
            tool = BrowserCheckTool(workspace=Path(tmp))
            result = tool(url=f"file://{page}", screenshot="shot.png", wait_ms=200,
                          actions="document.querySelector('button').click()")
            self.assertTrue(result.success, result.error)
            self.assertEqual(result.result["title"], "T")
            self.assertEqual(result.result["localStorage_keys"], ["k"])
            self.assertTrue((Path(tmp) / "shot.png").stat().st_size > 0)

    def test_missing_file_url_fails_cleanly(self) -> None:
        try:
            import playwright  # noqa: F401
        except ImportError:
            self.skipTest("playwright 未安装")
        with tempfile.TemporaryDirectory() as tmp:
            tool = BrowserCheckTool(workspace=Path(tmp))
            result = tool(url="file:///definitely/not/here.html", screenshot="s.png", wait_ms=100)
            self.assertFalse(result.success)


class FileImportToolTest(unittest.TestCase):
    def test_import_copies_between_workspaces_into_own_dir(self) -> None:
        from evoagentx.tools.file_import import FileImportTool

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "workspaces"
            (root / "dev").mkdir(parents=True)
            (root / "dev" / "app.js").write_text("console.log('real code')", encoding="utf-8")
            own = root / "release"
            own.mkdir()
            tool = FileImportTool(workspace=own, workspaces_root=root)
            result = tool(agent="dev", path="app.js", dest="final_package/app.js")
            self.assertTrue(result.success)
            self.assertTrue((own / "final_package" / "app.js").exists())
            self.assertEqual((own / "final_package" / "app.js").read_text(encoding="utf-8"),
                             "console.log('real code')")
            # 源文件未被改动；越界与未知 agent 被拒绝
            traversal = tool(agent="dev", path="../../etc/passwd", dest="x")
            self.assertFalse(traversal.success)
            self.assertIn("越界", traversal.error)
            unknown = tool(agent="ghost", path="a", dest="b")
            self.assertFalse(unknown.success)
            self.assertIn("不存在的工作区", unknown.error)


class CapabilityFallbackTest(unittest.TestCase):
    def test_role_fallback_when_capability_vocabulary_mismatches(self) -> None:
        from evoagentx.agents.agent_manager import AgentManager
        from evoagentx.agents.agent import Agent

        worker = Agent(name="fm", role="fund_manager", capabilities=["investment", "file_ops"])
        manager = AgentManager(agents=[worker])
        # 精确匹配：planner 发明了 worker 未声明的能力词 → 无精确匹配
        exact = manager._eligible({"id": "t", "role": "fund_manager",
                                   "capabilities": ["investment", "analysis"]})
        self.assertEqual(exact, [])
        # 回退：按角色找到 worker，并给出显式 mismatch 记录
        resolved, mismatch = manager._resolve_eligible({"id": "t", "role": "fund_manager",
                                                        "capabilities": ["investment", "analysis"]})
        self.assertEqual([a.name for a in resolved], ["fm"])
        self.assertEqual(mismatch["missing"], ["analysis"])
        # 角色也无人匹配 → 空，不回退
        empty, none_mismatch = manager._resolve_eligible({"id": "t2", "role": "writer",
                                                          "capabilities": []})
        self.assertEqual((empty, none_mismatch), ([], None))


if __name__ == "__main__":
    unittest.main()
