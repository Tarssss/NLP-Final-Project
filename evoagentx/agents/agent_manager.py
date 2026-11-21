from __future__ import annotations

import json
import time
from copy import deepcopy
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from graphlib import TopologicalSorter
from pathlib import Path
from typing import Any, Callable

from pydantic import Field

from ..communication.bus import MessageBus
from ..communication.conversation import ChatSession
from ..core.base_config import BaseConfig
from ..core.registry import Registry
from ..hitl.hitl import HumanInTheLoop
from ..tools.ask_user import AskUserTool
from .agent import Agent
from .task_planner import ClarificationRequired, TaskPlanner, validate_tasks


class AgentManager(BaseConfig):
    """DAG scheduling with bounded attempts and one active task per worker."""

    agents: list[Agent] = Field(default_factory=list)
    registry: Registry = Field(default_factory=Registry)
    memory_dir: Path = Path("memory_store")
    bus: MessageBus | None = None
    hitl: HumanInTheLoop | None = None
    session: ChatSession | None = None
    max_workers: int = Field(default=4, ge=1)
    max_retries: int = Field(default=1, ge=0, le=5)
    task_evaluator: Callable[[dict[str, Any], str, Agent], dict[str, Any]] | None = Field(default=None, exclude=True)

    def model_post_init(self, context: Any) -> None:
        names = [agent.name for agent in self.agents]
        if len(set(names)) != len(names):
            raise ValueError("Agent 名称必须唯一")
        for agent in self.agents:
            self.registry.register(agent.name, agent)

    def add(self, agent: Agent) -> None:
        if agent.name in self.registry.keys():
            raise ValueError(f"Agent 名称重复: {agent.name}")
        self.agents.append(agent)
        self.registry.register(agent.name, agent)

    def get(self, name: str) -> Agent:
        return self.registry.get(name)

    def _eligible(self, task: dict[str, Any]) -> list[Agent]:
        wanted = str(task.get("role", "general")).lower()
        requirements = task.get("capabilities", [])
        if not isinstance(requirements, list) or not all(isinstance(c, str) for c in requirements):
            raise ValueError(f"任务 {task['id']} 的 capabilities 必须是字符串数组")
        required = {c.lower() for c in requirements}
        return [agent for agent in self.agents
                if (wanted in {"", "general", "any"} or wanted == agent.role.lower()
                    or wanted in {c.lower() for c in agent.capabilities})
                and required.issubset({c.lower() for c in agent.capabilities})]

    def _resolve_eligible(self, task: dict[str, Any]) -> tuple[list[Agent], dict[str, Any] | None]:
        """精确匹配失败时按角色回退，并返回回退说明（记录到任务结果，不静默降级）。"""
        eligible = self._eligible(task)
        if eligible:
            return eligible, None
        wanted = str(task.get("role", "general")).lower()
        fallback = [agent for agent in self.agents
                    if wanted in {"", "general", "any"} or wanted == agent.role.lower()]
        if not fallback:
            return [], None
        missing = sorted({c.lower() for c in task.get("capabilities", [])}
                         - {c.lower() for c in fallback[0].capabilities})
        return fallback, {"required_capabilities": task.get("capabilities", []),
                          "missing": missing,
                          "note": f"无完全匹配 Worker，按角色 {task.get('role')} 回退执行"}


    def _match(self, task: dict[str, Any]) -> Agent:
        candidates = self._eligible(task)
        if not candidates:
            raise ValueError(f"没有符合角色/能力的 Agent: {task.get('role')}")
        return candidates[0]

    def start_session(self) -> ChatSession:
        bus = self.bus or MessageBus()
        if self.session is not None:
            for agent in self.agents:
                self.session.bus.unsubscribe(self.session.channel, agent.receive)
                self.session.bus.unsubscribe(f"dm:{agent.name}", agent.receive)
        self.bus = bus
        participants = ["human", "manager", "planner"] + [agent.name for agent in self.agents]
        self.session = ChatSession(participants=list(dict.fromkeys(participants)), bus=bus)
        for agent in self.agents:
            agent.bus = bus
            agent.hitl = self.hitl
            agent.connect_bus(self.session.channel)
            bus.subscribe(f"dm:{agent.name}", agent.receive)
            # worker→用户提问通道：会话建立时才确定 HITL/总线，此处注入工具实例。
            for tool in agent.tools:
                if isinstance(tool, AskUserTool):
                    tool.hitl = self.hitl
                    tool.bus = bus
        return self.session

    def delegate(self, from_agent: str, to_agent: str, task: str) -> str:
        session = self.session or self.start_session()
        target = self.get(to_agent)
        session.direct_message(from_agent, target.name, f"委派任务：{task}")
        output = target.run(task)
        session.direct_message(target.name, from_agent, output)
        return output

    def ask_human(self, question: str) -> str:
        if self.hitl is None:
            raise RuntimeError("未配置 HITL 实现")
        if self.session is not None:
            self.session.direct_message("manager", "human", question)
        answer = self.hitl.ask(question, risk_level="medium")
        if self.session is not None:
            self.session.direct_message("human", "manager", answer)
        return answer

    def _attempt(self, task: dict[str, Any], prompt: str, agent: Agent) -> dict[str, Any]:
        start = time.perf_counter()
        output = ""
        evaluation: dict[str, Any] = {"success": None, "verified": False, "reason": "未配置验收器"}
        try:
            output = agent.run(prompt)
            if not isinstance(output, str) or not output.strip():
                raise RuntimeError("Agent 未返回有效输出")
            if getattr(agent, "last_run_success", None) is False:
                raise RuntimeError("Agent 工具循环报告执行失败")
            if self.task_evaluator is not None:
                evaluation = self.task_evaluator(task, output, agent)
                if (not isinstance(evaluation, dict) or
                        (evaluation.get("success") is not None and not isinstance(evaluation.get("success"), bool))):
                    raise ValueError("验收器必须返回含 success=True/False/None 的字典")
            passed = evaluation.get("success")
            return {"agent": agent.name, "output": output, "runtime_success": True,
                    "success": passed is not False, "verified": passed,
                    "evaluation": evaluation,
                    "error": str(evaluation.get("reason", "验收失败")) if passed is False else None,
                    "elapsed_seconds": time.perf_counter() - start,
                    "workspace": str(agent.workspace.root.resolve()) if agent.workspace else None,
                    "tool_events": deepcopy(getattr(agent, "tool_events", []))}
        except Exception as exc:
            return {"agent": agent.name, "output": output, "runtime_success": False,
                    "success": False, "verified": False, "evaluation": evaluation,
                    "error": f"{type(exc).__name__}: {exc}",
                    "elapsed_seconds": time.perf_counter() - start,
                    "workspace": str(agent.workspace.root.resolve()) if agent.workspace else None,
                    "tool_events": deepcopy(getattr(agent, "tool_events", []))}

    def run_goal(self, goal: str, planner: TaskPlanner | None = None, *,
                 continue_session: bool = False) -> dict[str, Any]:
        if planner is None:
            planner = next((agent for agent in self.agents if isinstance(agent, TaskPlanner)), None)
        if planner is None:
            raise ValueError("缺少 TaskPlanner，无法分解任务")
        if not self.agents:
            raise ValueError("没有可用的 Worker Agent")
        started = time.perf_counter()
        session = self.session if continue_session and self.session is not None else self.start_session()
        planning_goal = goal
        if continue_session:
            public = [message for message in session.transcript() if message["channel"] == session.channel]
            if public:
                context = "\n".join(f"{m['sender']}: {m['content'][:500]}" for m in public[-12:])
                planning_goal = f"{goal}\n\nPrior public team discussion (context only):\n{context}"
        session.human_message(goal)
        try:
            plan = planner.plan(planning_goal)
        except ClarificationRequired as exc:
            answer = self.ask_human(str(exc)) if self.hitl is not None else ""
            if not answer.strip():
                return {"goal": goal, "status": "needs_input", "question": str(exc),
                        "subtasks": [], "results": [], "success": None,
                        "execution_success": False, "transcript": session.transcript()}
            try:
                plan = planner.plan(f"{planning_goal}\n用户补充：{answer}")
            except ClarificationRequired as followup:
                return {"goal": goal, "status": "needs_input", "question": str(followup),
                        "subtasks": [], "results": [], "success": None,
                        "execution_success": False, "transcript": session.transcript()}
        tasks = validate_tasks(plan)
        session.agent_message("planner", "任务计划：" + json.dumps(tasks, ensure_ascii=False))
        by_id = {task["id"]: task for task in tasks}
        # Validate every worker requirement before launching any partial execution;
        # 能力无精确匹配时按角色回退并显式记录（capability_mismatch），不静默降级也不直接判死。
        eligible: dict[str, list[Agent]] = {}
        capability_mismatch: dict[str, dict[str, Any]] = {}
        for task in tasks:
            resolved, mismatch = self._resolve_eligible(task)
            eligible[task["id"]] = resolved
            if mismatch:
                capability_mismatch[task["id"]] = mismatch
        graph = TopologicalSorter({task["id"]: task["depends_on"] for task in tasks})
        graph.prepare()
        pending: list[str] = []
        attempts: dict[str, list[dict[str, Any]]] = {task["id"]: [] for task in tasks}
        results: dict[str, dict[str, Any]] = {}
        running: dict[Any, tuple[str, Agent]] = {}
        busy: set[str] = set()

        def finish(task_id: str, status: str, error: str | None = None) -> None:
            history = attempts[task_id]
            latest = history[-1] if history else {}
            results[task_id] = {"task": by_id[task_id], "agent": latest.get("agent"),
                "output": latest.get("output", ""), "status": status,
                "workspace": latest.get("workspace"),
                "tool_events": latest.get("tool_events", []),
                "verified": latest.get("verified") if status == "completed" else False,
                "error": error or latest.get("error"), "attempts": history,
                "evaluation": latest.get("evaluation"),
                "capability_mismatch": capability_mismatch.get(task_id),
                "dependency_inputs": {dep: results[dep]["output"] for dep in by_id[task_id]["depends_on"]}}
            graph.done(task_id)
            if latest:
                agent = self.get(latest["agent"])
                evaluation = latest.get("evaluation", {})
                if (agent.use_long_term_memory and agent.memory_manager is not None
                        and isinstance(evaluation.get("success"), bool)):
                    try:
                        agent.memory_manager.reflect(by_id[task_id]["description"], latest["output"],
                                                     evaluation, agent=agent.name)
                    except Exception as exc:
                        # Reflection is auxiliary; retain the completed task and expose its error.
                        results[task_id]["reflection_error"] = f"{type(exc).__name__}: {exc}"
                elif (agent.use_long_term_memory and agent.memory_manager is not None
                        and latest.get("runtime_success") is False
                        and evaluation.get("success") is None):
                    # 运行时崩溃（步数耗尽、工具循环失败）没有验收结论，单独沉淀低置信经验。
                    try:
                        agent.memory_manager.record_runtime_failure(
                            by_id[task_id]["description"], agent.name,
                            str(latest.get("error") or "runtime failure"))
                    except Exception as exc:
                        results[task_id]["reflection_error"] = f"{type(exc).__name__}: {exc}"

        with ThreadPoolExecutor(max_workers=self.max_workers, thread_name_prefix="agent") as executor:
            while graph.is_active():
                pending.extend(graph.get_ready())
                for task_id in list(pending):
                    task = by_id[task_id]
                    failed = [dep for dep in task["depends_on"] if results[dep]["status"] != "completed"]
                    if failed:
                        pending.remove(task_id)
                        finish(task_id, "blocked", f"前置任务失败: {', '.join(failed)}")
                        continue
                    if not eligible[task_id]:
                        pending.remove(task_id)
                        finish(task_id, "failed", "没有满足角色和能力要求的 Worker")
                        continue
                    if len(running) >= self.max_workers:
                        continue
                    available = [agent for agent in eligible[task_id] if agent.name not in busy]
                    if not available:
                        continue
                    # On failure try another eligible worker first, retaining a bounded fallback.
                    used = [attempt["agent"] for attempt in attempts[task_id]]
                    agent = min(available, key=lambda item: used.count(item.name))
                    prompt = task["description"]
                    if task["depends_on"]:
                        inputs = {dep: {"agent": results[dep]["agent"], "output": results[dep]["output"]}
                                  for dep in task["depends_on"]}
                        prompt += "\n\n显式共享的前置任务输出（按任务 id）：\n" + json.dumps(inputs, ensure_ascii=False)
                    if attempts[task_id]:
                        prompt += "\n\n上次尝试未通过，请修正：" + str(attempts[task_id][-1].get("error"))
                    session.agent_message("manager", f"将 {task_id}「{task['title']}」委派给 {agent.name}，第 {len(used) + 1} 次尝试")
                    future = executor.submit(self._attempt, task, prompt, agent)
                    running[future] = (task_id, agent)
                    busy.add(agent.name)
                    pending.remove(task_id)
                if not running:
                    if pending:
                        raise RuntimeError(f"调度停滞，没有可用 Worker: {pending}")
                    continue
                done, _ = wait(running, return_when=FIRST_COMPLETED)
                for future in done:
                    task_id, agent = running.pop(future)
                    busy.remove(agent.name)
                    attempt = future.result()
                    attempts[task_id].append(attempt)
                    session.agent_message(agent.name, attempt["output"] or str(attempt["error"]))
                    if attempt["success"]:
                        finish(task_id, "completed")
                    elif len(attempts[task_id]) <= by_id[task_id].get("max_retries", self.max_retries):
                        pending.append(task_id)
                    else:
                        finish(task_id, "failed")
        ordered = [results[task["id"]] for task in tasks]
        execution_success = all(item["status"] == "completed" for item in ordered)
        verified = all(item["verified"] is True for item in ordered)
        success = (True if verified else None) if execution_success else False
        session.agent_message("manager", "执行结束：" + json.dumps(
            {"execution_success": execution_success, "verified_success": success}, ensure_ascii=False))
        return {"goal": goal, "subtasks": tasks, "results": ordered,
                "status": "completed" if execution_success else "failed", "success": success,
                "execution_success": execution_success,
                "elapsed_seconds": time.perf_counter() - started, "transcript": session.transcript()}
