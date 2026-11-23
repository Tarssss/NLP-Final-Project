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

    @staticmethod
    def _file_diagnostic(workspace: Path, rule_path: str) -> dict[str, Any]:
        """文件类验收失败时的自纠诊断：检查器实际查找的绝对路径 + 工作区现有条目。

        实测教训（并行批次 r2）：验收规则路径与实际写路径不一致时，agent 连续 3 次
        盲重试——因为失败原因只有 "Acceptance check failed"，看不到检查器在找哪里。
        """
        diagnostic: dict[str, Any] = {"workspace_root": str(workspace)}
        try:
            ws = AgentWorkspace(root=workspace)
            checked = ws.resolve(str(rule_path))
            diagnostic["checked_path"] = str(checked)
        except WorkspaceViolation as exc:
            diagnostic["checked_path"] = None
            diagnostic["reason_note"] = f"规则路径越界: {exc}"
            return diagnostic
        try:
            entries = sorted(p.name for p in ws.root.iterdir() if p.is_file())
            diagnostic["workspace_entries"] = entries[:20]
        except OSError:
            pass
        return diagnostic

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
                diagnostic = self._file_diagnostic(workspace, str(rule["path"]))
                if kind == "file_exists":
                    passed = path.is_file()
                    if not passed:
                        return {"rule": rule, "passed": False, "verified": True,
                                "reason": (f"check failed: 文件不存在。检查的绝对路径: "
                                           f"{diagnostic.get('checked_path')}；工作区现有文件: "
                                           f"{diagnostic.get('workspace_entries')}"),
                                **diagnostic}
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
            failure: dict[str, Any] = {"rule": rule, "passed": False, "verified": True,
                                       "reason": f"{type(exc).__name__}: {exc}"}
            if kind in {"file_exists", "file_contains", "file_json_equals", "python_unittest"} \
                    and workspace is not None:
                failure.update(self._file_diagnostic(workspace, str(rule.get("path", ""))))
            return failure

    def evaluate_task(self, task: dict[str, Any], output: str, agent: Any) -> dict[str, Any]:
        workspace = agent.workspace.root if agent.workspace else None
        checks = [self.check(rule, output, workspace) for rule in task.get("acceptance", [])]
        return self.summarize(checks)

    @staticmethod
    def summarize(checks: list[dict[str, Any]]) -> dict[str, Any]:
        verified = bool(checks) and all(c["verified"] for c in checks)
        completed = verified and all(c["passed"] for c in checks)
        # 重试提示只携带 reason——失败项的诊断必须并入，否则 agent 只能看到
        # "Acceptance check failed" 而盲重试（实测并行批次 r2：3 次循环无诊断信息）。
        if completed:
            reason = "All acceptance checks passed"
        elif verified:
            failed = [c for c in checks if not c["passed"]]
            details = []
            for c in failed[:5]:
                rule = c.get("rule")
                label = rule.get("path") if isinstance(rule, dict) else str(rule)
                detail = str(c.get("reason", ""))[:220]
                details.append(f"[{str(label)[:80]}] {detail}")
            reason = "Acceptance check failed: " + " | ".join(details)
        else:
            reason = "No complete machine-verifiable acceptance"
        return {"completed": completed, "success": completed if verified else None,
                "verified": verified, "checks": checks, "reason": reason,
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
