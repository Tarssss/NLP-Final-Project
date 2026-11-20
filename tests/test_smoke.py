from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from evoagentx.benchmark.measures import ExecutionTime, TaskCompletionRate
from evoagentx.communication.bus import MessageBus
from evoagentx.config import Config
from evoagentx.hitl.approval_manager import ApprovalManager
from evoagentx.models.mock_model import MockLLM
from evoagentx.tools.file_tool import FileTool
from evoagentx.utils.workspace import AgentWorkspace


class SmokeTest(unittest.TestCase):
    def test_mock_llm(self) -> None:
        llm = MockLLM()
        resp = llm.generate([{"role": "user", "content": "hello"}])
        self.assertIn("hello", resp.content)

    def test_config_and_agents(self) -> None:
        cfg = Config.from_file("configs/offline.yaml")
        agents = cfg.build_agents()
        self.assertGreaterEqual(len(agents), 2)

    def test_workspace_isolation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws = AgentWorkspace(root=Path(tmp) / "agent-a")
            tool = FileTool(workspace=ws.root)
            res = tool(mode="write", path="x.txt", content="secret")
            self.assertTrue(res.success)
            self.assertEqual(ws.read_text("x.txt"), "secret")
            with self.assertRaises(Exception):
                ws.resolve("../outside.txt")

    def test_metrics(self) -> None:
        cr = TaskCompletionRate(completed=3, total=4)
        self.assertAlmostEqual(cr.value(), 0.75)
        et = ExecutionTime(seconds=1.5)
        self.assertEqual(et.seconds, 1.5)

    def test_communication_channels(self) -> None:
        bus = MessageBus()
        group = bus.group("human", ["agent-a", "agent-b"], "hello group", channel="group:1")
        direct = bus.direct("agent-a", "human", "hello dm")
        self.assertEqual(group.channel, "group:1")
        self.assertEqual(direct.channel, "dm:human")
        self.assertEqual(len(bus.history), 2)

    def test_agent_wiring(self) -> None:
        cfg = Config.from_file("configs/offline.yaml")
        agents = cfg.build_agents()
        by_name = {agent.name: agent for agent in agents}
        for agent in agents:
            self.assertIsNotNone(agent.workspace)
            self.assertIsNotNone(agent.long_term_memory)
        self.assertEqual([t.name for t in by_name["planner"].tools], [])
        self.assertIn("file_tool", [t.name for t in by_name["executor"].tools])

    def test_hitl_approval_policy(self) -> None:
        manager = ApprovalManager()
        self.assertTrue(manager.require_approval("file_tool.delete"))
        self.assertTrue(manager.require_approval("git.push"))
        self.assertFalse(manager.require_approval("file_tool.read"))


if __name__ == "__main__":
    unittest.main()

