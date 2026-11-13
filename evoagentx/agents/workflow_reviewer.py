from __future__ import annotations

from typing import Any

from .agent import Agent


class WorkflowReviewer(Agent):
    """Produce trace-grounded improvement suggestions without self-grading."""

    def review(self, workflow: dict[str, Any], evaluation: dict[str, Any] | None = None) -> dict[str, Any]:
        evaluation = evaluation or {}
        verified = evaluation.get("verified") is True and isinstance(evaluation.get("success"), bool)
        suggestions = []
        for result in workflow.get("results", []):
            task_id = result.get("task", {}).get("id", "unknown")
            status = result.get("status")
            if status in {"failed", "blocked"}:
                suggestions.append({"task_id": task_id, "kind": status,
                    "evidence": result.get("error", "No additional error evidence"),
                    "recommendation": "Repair the failed prerequisite before rerunning dependents."
                        if status == "blocked" else "Inspect the recorded failure and eligible worker capabilities."})
            if len(result.get("attempts", [])) > 1:
                suggestions.append({"task_id": task_id, "kind": "retry",
                    "evidence": [a.get("error") for a in result["attempts"] if a.get("error")],
                    "recommendation": "Use the recorded failed checks to improve the first attempt prompt."})
            if result.get("verified") is None:
                suggestions.append({"task_id": task_id, "kind": "unverified",
                    "evidence": "Runtime completion has no machine-verifiable task acceptance.",
                    "recommendation": "Supply independent acceptance checks before claiming task success."})
        if not verified:
            suggestions.append({"kind": "missing_external_evaluation",
                "evidence": evaluation.get("reason", "No independent workflow evaluation supplied"),
                "recommendation": "Evaluate with instructor/test-author criteria; agent assertions are not ground truth."})
        elif not evaluation["success"]:
            suggestions.append({"kind": "acceptance_failure", "evidence": evaluation.get("checks", []),
                "recommendation": "Fix the failing external acceptance checks and retain the original failed trace."})
        return {"execution_success": workflow.get("execution_success"), "verified": verified,
                "success": evaluation.get("success") if verified else None,
                "evaluation": evaluation, "suggestions": suggestions}
