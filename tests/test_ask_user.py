from __future__ import annotations

import hashlib
import tempfile
import unittest
from pathlib import Path

from evoagentx.config import Config
from evoagentx.communication.bus import MessageBus
from evoagentx.hitl.hitl import HumanInTheLoop
from evoagentx.tools.ask_user import AskUserTool
from evoagentx.tools.file_import import FileImportTool
from evoagentx.tools.file_tool import FileTool
from evoagentx.tools.shared_read import SharedReadTool


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class ToolLevelChecksumTest(unittest.TestCase):
    def test_file_tool_write_update_returns_sha256(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tool = FileTool(workspace=Path(tmp))
            written = tool(mode="write", path="a.txt", content="hello")
            self.assertTrue(written.success)
            self.assertEqual(written.result["sha256"], sha(Path(tmp) / "a.txt"))
            updated = tool(mode="update", path="a.txt", old="hello", new="world")
            self.assertEqual(updated.result["sha256"], sha(Path(tmp) / "a.txt"))
            appended = tool(mode="append", path="a.txt", content="!")
            self.assertEqual(appended.result["sha256"], sha(Path(tmp) / "a.txt"))

    def test_shared_read_returns_source_sha256(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "workspaces"
            (root / "dev").mkdir(parents=True)
            (root / "dev" / "server.py").write_text("print(1)", encoding="utf-8")
            tool = SharedReadTool(workspaces_root=root)
            result = tool(mode="read", agent="dev", path="server.py")
            self.assertEqual(result.result["sha256"], sha(root / "dev" / "server.py"))

    def test_file_import_returns_sha256(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "workspaces"
            (root / "dev").mkdir(parents=True)
            (root / "rel").mkdir()
            (root / "dev" / "app.js").write_text("x", encoding="utf-8")
            tool = FileImportTool(workspace=root / "rel", workspaces_root=root)
            result = tool(agent="dev", path="app.js", dest="pkg/app.js")
            self.assertEqual(result.result["sha256"], sha(root / "rel" / "pkg" / "app.js"))


class AskUserToolTest(unittest.TestCase):
    def _tool(self, hitl: HumanInTheLoop | None, max_asks: int = 2) -> AskUserTool:
        return AskUserTool(agent_name="qa", hitl=hitl, max_asks=max_asks)

    def test_scripted_hitl_answer_and_cap(self) -> None:
        hitl = HumanInTheLoop(enabled=True, responses=["用 SQLite 即可", "无需登录"])
        tool = self._tool(hitl)
        first = tool(question="技术栈用什么数据库？")
        self.assertEqual(first.result["answer"], "用 SQLite 即可")
        second = tool(question="需要登录吗？")
        self.assertEqual(second.result["answer"], "无需登录")
        third = tool(question="还想问")
        self.assertFalse(third.success)
        self.assertIn("次数已用完", third.error)

    def test_no_hitl_channel_fails_with_clear_guidance(self) -> None:
        tool = self._tool(None)
        failed = tool(question="在吗")
        self.assertFalse(failed.success)
        self.assertIn("无 HITL 通道", failed.error)
        self.assertIn("假设登记表", failed.error)

    def test_empty_question_rejected(self) -> None:
        tool = self._tool(HumanInTheLoop(enabled=True, responses=["x"]))
        self.assertFalse(tool(question="  ").success)

    def test_unanswered_user_gets_unconfirmed_note(self) -> None:
        hitl = HumanInTheLoop(enabled=False)
        tool = self._tool(hitl)
        result = tool(question="时区？")
        self.assertTrue(result.success)
        self.assertEqual(result.result["answer"], "")
        self.assertIn("未确认", result.result["note"])


class AskUserWiringTest(unittest.TestCase):
    def test_start_session_injects_hitl_and_bus(self) -> None:
        hitl = HumanInTheLoop(enabled=True, responses=["ok"])
        with tempfile.TemporaryDirectory() as tmp:
            cfg = Config(llm_config={"llm_type": "MockLLM"}, runtime_dir=str(Path(tmp) / "rt"),
                         agents=[{"name": "worker", "role": "coder", "capabilities": ["coding"], "tools": ["file_tool", "ask_user"]}])
            manager = cfg.build_manager()
            manager.hitl = hitl
            manager.bus = MessageBus()
            tool = next(t for t in manager.get("worker").tools if isinstance(t, AskUserTool))
            self.assertIsNone(tool.hitl)  # 会话建立前未注入
            manager.start_session()
            self.assertIs(tool.hitl, hitl)
            self.assertIsNotNone(tool.bus)
            answered = tool(question="用什么数据库")
            self.assertTrue(answered.success)
            self.assertEqual(answered.result["answer"], "ok")  # ScriptedConsole 由 responses 驱动
            # 问答经总线留痕
            contents = [m.content for m in manager.bus.history]
            self.assertTrue(any("[worker 提问]" in c for c in contents))
            self.assertTrue(any("[用户答复]" in c for c in contents))

    def test_generated_worker_has_no_ask_user(self) -> None:
        from evoagentx.agents.agent_generator import AgentGenerator
        from evoagentx.models.base_model import BaseLLM, LLMResponse

        class JsonModel(BaseLLM):
            def __init__(self, content: str):
                self.content = content

            def generate(self, messages, tools=None):
                return LLMResponse(content=self.content)

        import json as _json
        with tempfile.TemporaryDirectory() as tmp:
            cfg = Config(llm_config={"llm_type": "MockLLM"}, runtime_dir=tmp, memory_enabled=False)
            spec = {"name": "worker", "role": "coder", "capabilities": ["coding"],
                    "tools": ["file_tool"]}
            generator = AgentGenerator(llm=JsonModel("```json\n" + _json.dumps(spec) + "\n```"))
            generated = generator.generate("worker", config=cfg, allowed_tools=["file_tool"])
            self.assertNotIn("ask_user", [t.name for t in generated.tools])


if __name__ == "__main__":
    unittest.main()
