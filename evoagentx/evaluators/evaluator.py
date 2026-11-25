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

    # 路径约定规范化候选前缀（实测 ser-r3：planner 把任务描述的 /workspace/<owner>/<path>
    # 容器约定路径写进了 acceptance 规则，evaluator 按相对解析触发越界——同一文件永远判失败）。
    _PATH_CONVENTION_PREFIXES = ("/workspace/", "/workspace\\", "\\workspace\\")

    def _resolve_file_candidates(self, ws: AgentWorkspace, rule_path: str) -> tuple[list[Path], str | None]:
        """按已知路径约定生成候选并解析；返回（可解析候选列表， 规范化说明）。

        约定：/workspace/<owner>/<path> ≡ <owner> 工作区内的 <path>。候选依次为
        原路径、剥 /workspace/ 前缀（<owner>/<path>）、剥 /workspace/<执行者>/ 前缀（<path>）——
        逐个解析（越界候选跳过），全部越界才抛出；避免同一文件因约定前缀永远判失败。
        """
        candidates = [rule_path]
        stripped = rule_path.replace("\\", "/")
        for prefix in self._PATH_CONVENTION_PREFIXES:
            if stripped.lower().startswith(prefix.lower()):
                without = stripped[len(prefix):]
                candidates.append(without)
                owner_seg = without.split("/", 1)[0]
                if "/" in without and owner_seg == ws.root.resolve().name:
                    candidates.append(without.split("/", 1)[1])
                break
        resolved: list[Path] = []
        violation: Exception | None = None
        for candidate in candidates:
            try:
                resolved.append(ws.resolve(candidate))
            except WorkspaceViolation as exc:
                violation = violation or exc
        if not resolved and violation is not None:
            raise violation
        return resolved, (candidates[1] if len(candidates) > 1 else None)

    def _pick_existing(self, candidates: list[Path]) -> Path:
        """file_exists 类检查：第一个真实存在的候选优先；全缺失时用第一个候选做诊断。"""
        for candidate in candidates:
            if candidate.is_file():
                return candidate
        return candidates[0]

    def check(self, rule: dict[str, Any] | str, output: str,
              workspace: Path | None = None) -> dict[str, Any]:
        if isinstance(rule, str):
            return {"passed": False, "verified": False, "rule": rule,
                    "reason": "Natural-language acceptance requires human review"}
        kind = rule.get("type", "")
        normalized = None  # 文件类检查的路径规范化说明（其余类型无）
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
                candidates, normalized = self._resolve_file_candidates(ws, str(rule["path"]))
                path = self._pick_existing(candidates)
                if kind == "file_exists":
                    passed = path.is_file()
                    if not passed:
                        tried = " → ".join(str(c) for c in candidates)
                        entries = sorted(q.name for q in ws.root.iterdir() if q.is_file())[:20]
                        return {"rule": rule, "passed": False, "verified": True,
                                "reason": (f"check failed: 文件不存在。尝试路径: {tried}；"
                                           f"工作区现有文件: {entries}"),
                                "checked_paths": [str(c) for c in candidates],
                                "normalized_from": normalized}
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
                    return {"rule": rule, "passed": passed, "verified": True,
                            "reason": evidence, "normalized_from": normalized}
            else:
                raise ValueError(f"Unsupported acceptance type: {kind}")
            return {"rule": rule, "passed": bool(passed), "verified": True,
                    "reason": "check passed" if passed else "check failed",
                    "normalized_from": normalized}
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
        # 重试提示只携带 reason——失败项诊断必须并入（实测教训：只有
        # "Acceptance check failed" 时 agent 会盲目重试三次，看不到路径差异）。
        if completed:
            reason = "All acceptance checks passed"
        elif verified:
            failed = [c for c in checks if not c["passed"]]
            details = []
            for c in failed[:5]:
                rule = c.get("rule")
                label = rule.get("path") if isinstance(rule, dict) else str(rule)
                details.append(f"[{str(label)[:80]}] {str(c.get('reason', ''))[:220]}")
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
