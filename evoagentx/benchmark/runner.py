from __future__ import annotations

import time
from typing import Any

from pydantic import Field

from ..agents.agent_manager import AgentManager
from ..agents.task_planner import TaskPlanner
from ..core.base_config import BaseConfig
from ..evaluators.evaluator import Evaluator
from .schema import EvaluationCase


class EvaluationRunner(BaseConfig):
    manager: AgentManager
    evaluator: Evaluator = Field(default_factory=Evaluator)
    planner: TaskPlanner | None = None
    cases: list[EvaluationCase] = Field(default_factory=list)
    manager_factory: Any = None
    planner_factory: Any = None

    def run(self) -> dict[str, Any]:
        started = time.perf_counter()
        records = []
        for case in self.cases:
            case_start = time.perf_counter()
            try:
                manager = self.manager_factory(case) if self.manager_factory else self.manager
                planner = self.planner_factory(case) if self.planner_factory else self.planner
                result = manager.run_goal(case.goal, planner=planner)
                by_name = {a.name: a for a in manager.agents}
                for item in result.get("results", []):
                    agent = by_name.get(item.get("agent"))
                    item["workspace"] = str(agent.workspace.root.resolve()) if agent and agent.workspace else None
                score = self.evaluator.evaluate({"case": case.model_dump(), "result": result})
            except Exception as exc:
                result = {"execution_success": False, "error": f"{type(exc).__name__}: {exc}"}
                score = {"completed": False, "success": False, "verified": False,
                         "score": 0.0, "reason": "Execution exception"}
            records.append({"case": case.case_id, "goal": case.goal, "result": result, "score": score,
                            "execution_time": time.perf_counter() - case_start})
        return {"cases": records, "execution_time": time.perf_counter() - started,
                "total": len(records), "completed": sum(r["score"]["completed"] for r in records),
                "completion_rate": sum(r["score"]["completed"] for r in records) / len(records) if records else 0.0,
                "unverified": sum(not r["score"]["verified"] for r in records)}
