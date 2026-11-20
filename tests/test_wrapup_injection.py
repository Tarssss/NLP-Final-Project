from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from typing import Any

from evoagentx.agents.action_agent import ActionAgent
from evoagentx.models.base_model import BaseLLM, LLMResponse
from evoagentx.tools.tool import Tool


class EchoTool(Tool):
    name: str = "echo"
    description: str = "echo probe"
    inputs: dict[str, dict[str, Any]] = {"text": {"type": "string"}}
    required: list[str] | None = ["text"]

    def run(self, **kwargs: Any) -> Any:
        return f"echo: {kwargs.get('text', '')}"


class AlwaysToolCallLLM(BaseLLM):
    """每次都发起一次 echo 工具调用，驱动 ReAct 循环直到步数耗尽。"""

    name = "AlwaysToolCallLLM"

    def __init__(self) -> None:
        self.snapshots: list[list[str]] = []

    def generate(self, messages: list[dict[str, Any]], tools=None) -> LLMResponse:
        self.snapshots.append([str(m.get("content", "")) for m in messages])
        call = {"id": f"call-{len(self.snapshots)}", "type": "function",
                "function": {"name": "echo", "arguments": json.dumps({"text": "go"})}}
        return LLMResponse(content="", tool_calls=[call], usage={}, raw={})


class WrapupInjectionTest(unittest.TestCase):
    def _agent(self, max_steps: int, llm: BaseLLM) -> ActionAgent:
        return ActionAgent(name="probe", role="coder", llm=llm, tools=[EchoTool()],
                           max_steps=max_steps,
                           workspace=None, approval_manager=None)

    def test_nudge_appears_once_in_last_three_steps(self) -> None:
        llm = AlwaysToolCallLLM()
        agent = self._agent(max_steps=6, llm=llm)
        output = agent.run("do probe")
        self.assertIn("工具循环达到上限", output)  # 用尽后返回失败占位串
        marker = "工具步数即将耗尽"
        # 注入的收尾提示在最终消息列表里只出现一次
        self.assertEqual(sum(marker in c for c in llm.snapshots[-1]), 1)
        # 前 3 步（step 0-2）看不到提示，从倒数第 3 步（step 3）开始可见
        first_seen = next(i for i, snap in enumerate(llm.snapshots)
                          if any(marker in c for c in snap))
        self.assertEqual(first_seen, 3)
        for i in range(3):
            self.assertFalse(any(marker in c for c in llm.snapshots[i]))

    def test_nudge_appears_for_small_budget_too(self) -> None:
        llm = AlwaysToolCallLLM()
        agent = self._agent(max_steps=1, llm=llm)
        agent.run("do probe")
        marker = "工具步数即将耗尽"
        self.assertTrue(any(marker in c for c in llm.snapshots[0]))


if __name__ == "__main__":
    unittest.main()
