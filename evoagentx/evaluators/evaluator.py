from __future__ import annotations

import json
import re
import subprocess
import sys
import uuid
from pathlib import Path
from typing import Any

from ..core.base_config import BaseConfig
from ..core.exception import WorkspaceViolation
from ..utils.workspace import AgentWorkspace
from ..tools.interpreter_python import run_bounded


class Evaluator(BaseConfig):
    """Acceptance checks supplied by a test author, never an agent's success claim.

    Natural-language criteria are retained as unverified. python_unittest executes
    trusted course tests in a local process; it is not an isolation boundary.
    """

    test_timeout: float = 30

    def check(self, rule: dict[str, Any] | str, output: str,
              workspace: Path | None = None) -> dict[str, Any]:
        if isinstance(rule, str):
            return {"passed": False, "verified": False, "rule": rule,
                    "reason": "Natural-language acceptance requires human review"}
        kind = rule.get("type", "")
        try:
            if kind == "output_contains":
                passed = str(rule["value"]) in output
            elif kind == "output_equals":
                passed = output.strip() == str(rule["value"]).strip()
            elif kind == "output_regex":
                passed = re.search(str(rule["value"]), output) is not None
            elif kind == "json_equals":
                passed = json.loads(output) == rule["value"]
            elif kind in {"file_exists", "file_contains", "file_json_equals", "python_unittest"}:
                if workspace is None:
                    raise ValueError("File acceptance requires an assigned worker workspace")
                ws = AgentWorkspace(root=workspace)
                path = ws.resolve(str(rule["path"]))
                if kind == "file_exists":
                    passed = path.is_file()
                elif kind == "file_contains":
                    passed = str(rule["value"]) in path.read_text(encoding="utf-8")
                elif kind == "file_json_equals":
                    passed = json.loads(path.read_text(encoding="utf-8")) == rule["value"]
                else:
                    if not path.is_file() or path.suffix != ".py":
                        raise ValueError("python_unittest.path must be a trusted Python test file")
                    marker = "__ACCEPTANCE_" + uuid.uuid4().hex + ":"
                    script = ("import json, unittest, sys\n"
                              f"suite=unittest.defaultTestLoader.discover({str(path.parent)!r},pattern={path.name!r})\n"
                              "result=unittest.TextTestRunner(verbosity=2).run(suite)\n"
                              "passed=result.wasSuccessful() and result.testsRun > len(result.skipped)\n"
                              f"print({marker!r}+json.dumps({{'passed':passed,'count':result.testsRun,'skipped':len(result.skipped)}}))\n"
                              "sys.exit(0 if passed else 1)\n")
                    process = run_bounded([sys.executable, "-X", "utf8", "-c", script],
                                          ws.root, self.test_timeout, 32768)
                    evidence = process["output"]
                    summaries = [line[len(marker):] for line in evidence.splitlines() if line.startswith(marker)]
                    passed = process["returncode"] == 0 and bool(summaries) and json.loads(summaries[-1])["passed"]
                    evidence = "\n".join(line for line in evidence.splitlines() if not line.startswith(marker))
                    return {"rule": rule, "passed": passed, "verified": True, "reason": evidence}
            else:
                raise ValueError(f"Unsupported acceptance type: {kind}")
            return {"rule": rule, "passed": bool(passed), "verified": True,
                    "reason": "check passed" if passed else "check failed"}
        except (OSError, ValueError, KeyError, TypeError, re.error, subprocess.TimeoutExpired, WorkspaceViolation) as exc:
            return {"rule": rule, "passed": False, "verified": True,
                    "reason": f"{type(exc).__name__}: {exc}"}

    def evaluate_task(self, task: dict[str, Any], output: str, agent: Any) -> dict[str, Any]:
        workspace = agent.workspace.root if agent.workspace else None
        checks = [self.check(rule, output, workspace) for rule in task.get("acceptance", [])]
        return self.summarize(checks)

    @staticmethod
    def summarize(checks: list[dict[str, Any]]) -> dict[str, Any]:
        verified = bool(checks) and all(c["verified"] for c in checks)
        completed = verified and all(c["passed"] for c in checks)
        return {"completed": completed, "success": completed if verified else None,
                "verified": verified, "checks": checks,
                "reason": "All acceptance checks passed" if completed else (
                    "Acceptance check failed" if verified else "No complete machine-verifiable acceptance"),
                "score": sum(c["passed"] for c in checks) / len(checks) if checks else 0.0}

    def evaluate(self, payload: dict[str, Any]) -> dict[str, Any]:
        case, result = payload["case"], payload["result"]
        outputs = result.get("results", [])
        checks = []
        for rule in case.get("acceptance", []):
            selected = outputs
            if isinstance(rule, dict) and rule.get("task_id"):
                selected = [r for r in outputs if r.get("task", {}).get("id") == rule["task_id"]]
                if not selected:
                    checks.append({"rule": rule, "passed": False, "verified": True,
                                   "reason": "Task ID not found"})
                    continue
            output = "\n".join(str(r.get("output", "")) for r in selected)
            workspace = None
            if len(selected) == 1 and selected[0].get("workspace"):
                workspace = Path(selected[0]["workspace"])
            checks.append(self.check(rule, output, workspace))
        score = self.summarize(checks)
        if result.get("execution_success") is False:
            score.update(completed=False, success=False, score=0.0, reason="Execution failed")
        return score
