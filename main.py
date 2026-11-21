from __future__ import annotations

import argparse
import json
import sys
import uuid
from pathlib import Path

from evoagentx.agents.task_planner import TaskPlanner
from evoagentx.benchmark.benchmark import Benchmark
from evoagentx.benchmark.course_dataset import CourseDataset
from evoagentx.communication.bus import MessageBus
from evoagentx.config import Config
from evoagentx.demo import run_demo
from evoagentx.models.model_utils import get_llm
from evoagentx.rag.rag import RAGPipeline


ROOT = Path(__file__).resolve().parent


def planner_for(cfg, manager):
    return TaskPlanner(name="planner", llm=get_llm(cfg.llm_config), max_tasks=cfg.max_tasks, worker_specs=[
        {"name": a.name, "role": a.role, "capabilities": a.capabilities} for a in manager.agents])


def main() -> int:
    parser = argparse.ArgumentParser(description="Multi-Agent NLP Final Project")
    sub = parser.add_subparsers(dest="command", required=True)
    demo = sub.add_parser("demo", help="Run one scripted offline integration fixture, no API key needed")
    demo.add_argument("--output", type=Path)
    run = sub.add_parser("run", help="Execute a goal with the configured model")
    run.add_argument("goal")
    benchmark = sub.add_parser("benchmark", help="Evaluate external JSON/JSONL acceptance cases")
    benchmark.add_argument("dataset")
    for command in (run, benchmark):
        command.add_argument("--config", default=str(ROOT / "configs/default.yaml"))
        command.add_argument("--output", type=Path)
        command.add_argument("--no-memory", action="store_true")
        command.add_argument("--no-skills", action="store_true",
                             help="Disable role SOP skill injection for ablation")
        command.add_argument("--memory-dir", help="Opt into a reusable per-agent memory directory")
        command.add_argument("--single-agent", action="store_true")
        command.add_argument("--interactive", action="store_true", help="Ask for high-risk approvals/clarifications")
    rag = sub.add_parser("rag", help="Search local Markdown/plain-text documents")
    rag.add_argument("directory")
    rag.add_argument("query")
    rag.add_argument("--top-k", type=int, default=3)
    args = parser.parse_args()
    try:
        if args.command == "rag":
            result = RAGPipeline.from_directory(args.directory).retrieve(args.query, args.top_k)
        elif args.command == "demo":
            output = (args.output or ROOT / "runs" / f"demo-{uuid.uuid4().hex[:8]}").resolve()
            result = run_demo(output)
            print(f"Artifact directory: {output}", file=sys.stderr)
        else:
            cfg = Config.from_file(args.config)
            cfg.memory_enabled = cfg.memory_enabled and not args.no_memory
            cfg.skills_enabled = cfg.skills_enabled and not args.no_skills
            if args.memory_dir:
                cfg.memory_dir = str(Path(args.memory_dir).resolve())
            run_id = uuid.uuid4().hex[:12]
            # A fresh per-run directory prevents stale artifacts from passing acceptance.
            cfg.runtime_dir = str(cfg.runtime_path() / run_id)
            manager = cfg.build_manager(interactive=args.interactive, single_agent=args.single_agent)
            manager.bus = MessageBus(storage_path=cfg.runtime_path() / "messages.jsonl")
            planner = planner_for(cfg, manager)
            if args.command == "run":
                result = manager.run_goal(args.goal, planner=planner)
            else:
                cases = CourseDataset().load(args.dataset)
                def manager_factory(case):
                    case_cfg = cfg.model_copy(update={"runtime_dir": str(cfg.runtime_path() / uuid.uuid4().hex[:8])})
                    return case_cfg.build_manager(interactive=args.interactive, single_agent=args.single_agent)
                result = Benchmark(manager=manager, planner=planner, manager_factory=manager_factory).run(cases)
                result.update(model=getattr(planner.llm, "model", planner.llm.name), memory_enabled=cfg.memory_enabled,
                              single_agent=args.single_agent, dataset=str(Path(args.dataset).resolve()))
            output = args.output or cfg.runtime_path() / "result.json"
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
            print(f"Result: {output.resolve()}", file=sys.stderr)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        if isinstance(result, dict):
            if result.get("execution_success") is False or result.get("score", {}).get("completed") is False:
                return 1
            if args.command == "benchmark" and result.get("completion_rate") != 1.0:
                return 1
        return 0
    except (ValueError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
