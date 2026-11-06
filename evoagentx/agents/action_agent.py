from __future__ import annotations

import json
from typing import Any

from pydantic import Field

from .agent import Agent


class ActionAgent(Agent):
    """「LLM 选工具 → 执行 → 观察 → 再决策」的可扩展 ReAct 循环。"""

    max_steps: int = 8
    tool_events: list[dict[str, Any]] = Field(default_factory=list)

    def run(self, task: str) -> str:
        if self.llm is None or not self.tools:
            return super().run(task)

        messages: list[dict[str, Any]] = []
        if self.system_prompt:
            messages.append({"role": "system", "content": self.system_prompt})
        messages.append({"role": "user", "content": task})
        schemas = [tool.get_tool_schema() for tool in self.tools]

        for _ in range(self.max_steps):
            response = self.llm.generate(messages, tools=schemas)
            if not response.tool_calls:
                if self.long_term_memory is not None:
                    self.long_term_memory.add(
                        {"agent": self.name, "task": task, "output": response.content, "success": True}
                    )
                return response.content

            messages.append(
                {
                    "role": "assistant",
                    "content": response.content,
                    "tool_calls": response.tool_calls,
                }
            )
            for call in response.tool_calls:
                function = call.get("function", {})
                tool_name = function.get("name", "")
                raw_args = function.get("arguments", "{}")
                args = json.loads(raw_args) if isinstance(raw_args, str) else raw_args
                tool = next((t for t in self.tools if t.name == tool_name), None)
                action_id = f"{tool_name}.{args.get('mode', '')}".rstrip(".")
                if tool is None:
                    observation = {"success": False, "error": f"未知工具: {tool_name}"}
                else:
                    if self.approval_manager and self.approval_manager.require_approval(action_id):
                        if self.hitl is None:
                            observation = {"success": False, "error": "该工具调用需要 HITL，但未配置 HITL"}
                        else:
                            answer = self.hitl.ask(
                                f"Agent {self.name} 请求执行关键操作 {tool_name}，参数：{args}",
                                ["批准", "拒绝"],
                                risk_level="high",
                            )
                            if answer not in {"批准", "approve", "yes", "y"}:
                                observation = {"success": False, "error": "人类拒绝执行"}
                            else:
                                observation = tool(**args).model_dump()
                    else:
                        observation = tool(**args).model_dump()

                self.tool_events.append({"tool": tool_name, "args": args, "result": observation})
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": call.get("id", ""),
                        "content": json.dumps(observation, ensure_ascii=False),
                    }
                )
        return "[max_steps reached] " + json.dumps(self.tool_events, ensure_ascii=False)

