from __future__ import annotations

from datetime import datetime, timezone
from pydantic import Field
from ..core.base_config import BaseConfig
from .long_term_memory import LongTermMemory
from .memory import ShortTermMemory


class MemoryManager(BaseConfig):
    """Retrieve individual experience and persist evaluator-grounded playbooks."""

    short_term: ShortTermMemory = Field(default_factory=ShortTermMemory)
    long_term: LongTermMemory | None = None

    def retrieve(self, query: str, limit: int = 5) -> list[dict]:
        if self.long_term is None:
            return []
        return self.long_term.search(query, limit=limit)

    def reflect(self, task: str, output: str, evaluation: dict, agent: str = "") -> dict:
        """Record deterministic lessons from external checks, not self-reported success.

        Only explicit boolean success is accepted. The raw evidence and test
        outcomes remain attached so later prompts can distinguish what was tested.
        No claim of automatic prompt optimisation or measured learning is made.
        """
        success = evaluation.get("success")
        if not isinstance(success, bool) or evaluation.get("verified") is False:
            raise ValueError("Reflection requires an explicit evaluator success/failure result")
        checks = evaluation.get("checks", evaluation.get("details", []))
        if not isinstance(checks, list):
            checks = [checks]
        failed = [check for check in checks if isinstance(check, dict)
                  and (check.get("passed") is False or check.get("success") is False)]
        lessons = []
        for check in failed:
            kind = check.get("type", check.get("kind", check.get("name", "check")))
            reason = check.get("reason", check.get("error", check.get("message", str(check))))
            lessons.append(f"Before claiming completion, repair failed {kind}: {reason}")
        if not lessons:
            lessons.append(
                "Reuse this approach only after rerunning the recorded acceptance checks."
                if success else
                "The evaluator rejected this attempt; inspect its evidence before reusing the output."
            )
        previous = self.long_term.records() if self.long_term is not None else []
        version = 1 + max((record.get("version", 0) for record in previous
                           if record.get("kind") == "reflection"), default=0)
        record = {
            "schema_version": 1, "kind": "reflection", "version": version,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "agent": agent, "task": task, "output": output,
            "success": success, "verified": True,
            "evaluation": evaluation, "lessons": lessons,
        }
        if self.long_term is not None:
            self.long_term.add(record)
        return record

    def playbook(self, limit: int = 5) -> list[dict]:
        if self.long_term is None or limit <= 0:
            return []
        records = [record for record in self.long_term.records()
                   if record.get("kind") == "reflection" and record.get("verified") is True]
        return [{key: record[key] for key in ("version", "task", "success", "lessons", "evaluation")}
                for record in records[-limit:]]

    def record_runtime_failure(self, task: str, agent: str, error: str) -> dict | None:
        """沉淀运行时失败（步数耗尽、工具循环异常），供后续任务检索规避。

        与 reflect 不同：这类失败没有验收器结论，记录 verified=False 且不进入
        playbook()，只作为低置信经验被检索到。long_term 不可用时静默返回 None。
        """
        if self.long_term is None:
            return None
        record = {
            "schema_version": 1, "kind": "runtime_failure", "version": 0,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "agent": agent, "task": task, "output": "", "success": False,
            "verified": False, "error": error,
            "lessons": [f"Runtime failure in a similar task, check this pitfall before executing: {error}"],
        }
        self.long_term.add(record)
        return record
