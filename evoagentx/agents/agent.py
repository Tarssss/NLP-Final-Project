from __future__ import annotations

from typing import Any

from pydantic import Field

from ..actions.action import Action
from ..communication.bus import MessageBus
from ..core.message import Message
from ..core.module import BaseModule
from ..hitl.approval_manager import ApprovalManager
from ..hitl.hitl import HumanInTheLoop
from ..memory.long_term_memory import LongTermMemory
from ..memory.memory_manager import MemoryManager
from ..memory.memory import ShortTermMemory
from ..models.base_model import BaseLLM
from ..tools.tool import Tool
from ..utils.workspace import AgentWorkspace


class Agent(BaseModule):
    """Agent 基类：持有 LLM、动作列表与短期记忆。"""

    name: str = ""
    description: str = ""
    role: str = "general"
    capabilities: list[str] = Field(default_factory=list)
    llm: BaseLLM | None = None
    system_prompt: str | None = None
    actions: list[Action] = Field(default_factory=list)
    tools: list[Tool] = Field(default_factory=list)
    workspace: AgentWorkspace | None = None
    bus: MessageBus | None = None
    hitl: HumanInTheLoop | None = None
    approval_manager: ApprovalManager | None = None
    short_term_memory: ShortTermMemory = Field(default_factory=ShortTermMemory)
    long_term_memory: LongTermMemory | None = None
    memory_manager: MemoryManager | None = None
    use_long_term_memory: bool = False

    def receive(self, message: Message) -> None:
        self.short_term_memory.add(message)

    def connect_bus(self, channel: str) -> None:
        if self.bus is not None:
            self.bus.subscribe(channel, self.receive)

    def run(self, task: str) -> str:
        """默认执行：检索个人记忆 → 调用 LLM → 写回执行经验。"""
        if self.llm is None:
            return f"[{self.name}] 未配置 LLM，任务: {task}"
        messages: list[dict[str, Any]] = []
        if self.system_prompt:
            messages.append({"role": "system", "content": self.system_prompt})

        memories = []
        if self.memory_manager is not None:
            memories = self.memory_manager.retrieve(task)
        elif self.use_long_term_memory and self.long_term_memory is not None:
            memories = self.long_term_memory.search(task)
        if memories:
            messages.append(
                {
                    "role": "system",
                    "content": "相关历史经验：\n"
                    + "\n".join(str(m)[:500] for m in memories[:5]),
                }
            )

        messages.append({"role": "user", "content": task})
        output = self.llm.generate(messages).content

        if self.long_term_memory is not None:
            self.long_term_memory.add(
                {"agent": self.name, "task": task, "output": output, "success": bool(output)}
            )
        return output

