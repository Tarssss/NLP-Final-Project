from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

from evoagentx.agents.agent_manager import AgentManager
from evoagentx.agents.task_planner import TaskPlanner
from evoagentx.benchmark.measures import ExecutionTime, TaskCompletionRate
from evoagentx.communication.bus import MessageBus
from evoagentx.config import Config
from evoagentx.hitl.hitl import HumanInTheLoop
from evoagentx.models.model_utils import get_llm
from evoagentx.tools.file_tool import FileTool
from evoagentx.tools.interpreter_python import PythonInterpreter
from evoagentx.utils.workspace import AgentWorkspace


def run_demo(config_path: str | None = None) -> None:
    root = Path(__file__).resolve().parent
    cfg = Config.from_file(config_path or str(root / "configs" / "default.yaml"))
    agents = cfg.build_agents()
    print(f"已加载 {len(agents)} 个 Agent: {[a.name for a in agents]}")

    start = time.time()
    completion = TaskCompletionRate()

    for agent in agents:
        # 每个 Agent 一个独立 workspace，模拟沙箱隔离。
        ws = AgentWorkspace(root=Path("workspaces") / agent.name)
        ws.ensure()

        completion.total += 1
        file_tool = FileTool(workspace=ws.root)
        write_result = file_tool(
            mode="write",
            path="result.md",
            content=f"# {agent.name}\n\nLLM 输出: {agent.run('做一次骨架自检')}\n",
        )
        if write_result.success:
            completion.completed += 1
        print(f"[{agent.name}] file.write -> {write_result.success} ({write_result.elapsed_seconds:.3f}s)")

        completion.total += 1
        py = PythonInterpreter(workspace=ws.root)
        py_result = py(code="print('sandbox ok')")
        if py_result.success:
            completion.completed += 1
        print(f"[{agent.name}] python.run -> {py_result.success}")

    elapsed = ExecutionTime(seconds=time.time() - start)
    print("\n=== 指标 ===")
    print(f"Task Completion Rate: {completion.value():.2%} ({completion.completed}/{completion.total})")
    print(f"Execution Time: {elapsed.seconds:.3f}s")


def main() -> None:
    parser = argparse.ArgumentParser(description="NLP Final Project — Multi-Agent Collaborative Platform")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("demo", help="运行离线端到端自检")
    run_parser = sub.add_parser("run", help="把高层目标交给多 Agent 协作执行")
    run_parser.add_argument("goal", help="要执行的高层目标")
    args = parser.parse_args()

    if args.command == "demo":
        run_demo()
    elif args.command == "run":
        run_goal(args.goal)


def run_goal(goal: str) -> None:
    root = Path(__file__).resolve().parent
    cfg = Config.from_file(str(root / "configs" / "default.yaml"))
    llm = get_llm(cfg.llm_config)
    planner = TaskPlanner(
        name="planner",
        description="高层任务分解",
        llm=llm,
        role="manager",
    )
    workers = [a for a in cfg.build_agents() if a.name != "planner"]
    manager = AgentManager(
        agents=workers,
        bus=MessageBus(),
        hitl=HumanInTheLoop(),
    )
    result = manager.run_goal(goal, planner=planner)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

