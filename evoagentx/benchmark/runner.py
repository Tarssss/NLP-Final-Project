from __future__ import annotations

import time
from typing import Any

from pydantic import Field

from ..agents.agent_manager import AgentManager
from ..core.base_config import BaseConfig
from ..evaluators.evaluator import Evaluator
from .schema import EvaluationCase


class EvaluationRunner(BaseConfig):
    """把 AgentManager、Evaluator 和课程 Test Set 串成评测流水线。"""

    manager: AgentManager
    evaluator: Evaluator
    cases: list[EvaluationCase] = Field(default_factory=list)

    def run(self) -> dict[str, Any]:
        started = time.time()
        records: list[dict[str, Any]] = []
        for case in self.cases:
            result = self.manager.run_goal(case.goal)
            score = self.evaluator.evaluate(
                {"case": case.model_dump(), "result": result}
            )
            records.append({"case": case.case_id, "result": result, "score": score})
        return {
            "cases": records,
            "execution_time": time.time() - started,
            "completion_rate": (
                sum(1 for r in records if r["score"].get("completed", False)) / len(records)
                if records
                else 0.0
            ),
        }

