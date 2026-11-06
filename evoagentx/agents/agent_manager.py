from __future__ import annotations

from pathlib import Path
from typing import Any

from ..communication.bus import MessageBus
from ..communication.conversation import ChatSession
from ..core.base_config import BaseConfig
from ..core.registry import Registry
from ..hitl.hitl import HumanInTheLoop
from .agent import Agent
from .task_planner import TaskPlanner


class AgentManager(BaseConfig):
    """创建并管理一组 Agent：任务分解 → 能力匹配 → 委派 → 汇总。"""

    agents: list[Agent] = []
    registry: Registry = Registry()
    memory_dir: Path = Path("memory_store")
    bus: MessageBus | None = None
    hitl: HumanInTheLoop | None = None
    session: ChatSession | None = None

    def add(self, agent: Agent) -> None:
        self.agents.append(agent)
        self.registry.register(agent.name, agent)

    def get(self, name: str) -> Agent:
        return self.registry.get(name)

    def _match(self, task: dict[str, Any]) -> Agent:
        wanted = str(task.get("role", "")).lower()
        for agent in self.agents:
            if wanted and (
                wanted == agent.role.lower()
                or wanted in [c.lower() for c in agent.capabilities]
            ):
                return agent
        return self.agents[0]

    def start_session(self) -> ChatSession:
        """创建人 + 多 Agent 群聊，并把通信/HITL 依赖注入每个 Agent。"""
        bus = self.bus or MessageBus()
        participants = ["human"] + [a.name for a in self.agents]
        self.session = ChatSession(participants=participants, bus=bus)
        for agent in self.agents:
            agent.bus = bus
            agent.hitl = self.hitl
            agent.connect_bus(self.session.channel)
        return self.session

    def delegate(self, from_agent: str, to_agent: str, task: str) -> str:
        """Agent-to-Agent 委派入口（通过私聊发出请求后执行）。"""
        session = self.session or self.start_session()
        target = self.get(to_agent)
        session.direct_message(from_agent, target.name, f"委派任务：{task}")
        output = target.run(task)
        session.direct_message(target.name, from_agent, output)
        return output

    def ask_human(self, question: str) -> str:
        """HITL 入口：没有 HITL 实现时明确失败，而不是静默继续。"""
        if self.hitl is None:
            raise RuntimeError("未配置 HITL 实现")
        if self.session is not None:
            self.session.direct_message("manager", "human", question)
        return self.hitl.ask(question, risk_level="medium")

    def run_goal(self, goal: str, planner: TaskPlanner | None = None) -> dict[str, Any]:
        if planner is None:
            planner = next((a for a in self.agents if isinstance(a, TaskPlanner)), None)
        if planner is None:
            raise ValueError("缺少 TaskPlanner，无法分解任务")
        if not self.agents:
            raise ValueError("没有可用的 Worker Agent")

        session = self.start_session()
        session.human_message(goal)
        tasks = planner.plan(goal)
        session.agent_message("planner", f"任务计划：{tasks}")
        results: list[dict[str, Any]] = []
        for task in tasks:
            agent = self._match(task)
            session.agent_message("manager", f"将「{task['title']}」委派给 {agent.name}")
            output = agent.run(task["description"])
            session.agent_message(agent.name, output)
            results.append({"task": task, "agent": agent.name, "output": output})
        session.agent_message("manager", "全部子任务执行结束")
        return {
            "goal": goal,
            "subtasks": tasks,
            "results": results,
            "transcript": session.transcript(),
        }

