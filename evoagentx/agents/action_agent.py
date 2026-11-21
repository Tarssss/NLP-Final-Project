from __future__ import annotations

import json
from typing import Any

from pydantic import Field

from ..hitl.approval_manager import ApprovalManager
from .agent import Agent


class ActionAgent(Agent):
    """Bounded ReAct loop; runtime completion is separate from task acceptance."""

    max_steps: int = Field(default=8, ge=1, le=100)
    tool_events: list[dict[str, Any]] = Field(default_factory=list)
    last_run_status: str = "idle"
    unresolved_integrity_errors: list[dict[str, Any]] = Field(default_factory=list)

    def run(self, task: str) -> str:
        self.tool_events = []
        self.last_run_success = False
        self.last_run_status = "running"
        self.unresolved_integrity_errors = []
        integrity_failures: dict[tuple[str, str, str, str], dict[str, Any]] = {}
        if self.llm is None or not self.tools:
            output = super().run(task)
            self.last_run_status = "completed" if self.last_run_success else "failed"
            return output
        messages = self.build_messages(task)
        schemas = [tool.get_tool_schema() for tool in self.tools]
        wrapup_injected = False
        for step in range(self.max_steps):
            remaining = self.max_steps - step
            if not wrapup_injected and remaining <= 3:
                # 临近步数上限的收尾注入：实测撞上限的任务全部以失败占位串告终，
                # 提前转入"写盘 + 总结"至少保住部分成果。
                messages.append({"role": "system", "content":
                    f"工具步数即将耗尽（剩 {remaining} 步）：立即停止探索与重试，"
                    "把已完成的成果用 file_tool 写入你的工作目录，然后直接输出最终总结。"})
                wrapup_injected = True
            response = self.llm.generate(messages, tools=schemas)
            if not response.tool_calls:
                output = response.content
                self.unresolved_integrity_errors = list(integrity_failures.values())
                if integrity_failures:
                    self.last_run_status = "blocked"
                    output = json.dumps({"status": "blocked", "reason": "unresolved_artifact_integrity",
                                         "unresolved": self.unresolved_integrity_errors,
                                         "summary": output}, ensure_ascii=False)
                else:
                    self.last_run_success = bool(output.strip())
                    self.last_run_status = "completed" if self.last_run_success else "failed"
                self.remember_output(task, output)
                return output
            messages.append({"role": "assistant", "content": response.content,
                             "tool_calls": response.tool_calls})
            for index, call in enumerate(response.tool_calls):
                tool_name = ""
                args: dict[str, Any] = {}
                try:
                    function = call.get("function", {})
                    if not isinstance(function, dict):
                        raise ValueError("工具 function 必须是对象")
                    tool_name = function.get("name", "")
                    raw_args = function.get("arguments", "{}")
                    args = json.loads(raw_args) if isinstance(raw_args, str) else raw_args
                    if not isinstance(args, dict):
                        raise ValueError("工具参数必须为 JSON 对象")
                    tool = next((t for t in self.tools if t.name == tool_name), None)
                    if tool is None:
                        raise ValueError(f"未授权或未知工具: {tool_name}")
                    action_id = tool.approval_action(args)
                    approval = self.approval_manager or ApprovalManager()
                    if approval.require_approval(action_id):
                        answer = self.hitl.ask(
                            f"Agent {self.name}: {action_id}\n{json.dumps(args, ensure_ascii=False)}",
                            ["批准", "拒绝"], risk_level=approval.risk_level(action_id),
                        ) if self.hitl else "拒绝"
                        approved = answer.strip().lower() in {"批准", "approve", "yes", "y"}
                        approval.record(action_id, approved, agent=self.name, details=args)
                        if not approved:
                            raise PermissionError("操作未获批准" if self.hitl else "需要 HITL，当前未配置")
                    observation = tool(**args).model_dump()
                except (ValueError, TypeError, PermissionError, EOFError) as exc:
                    observation = {"success": False, "error": str(exc)}
                result = observation.get("result")
                if tool_name in {"shared_read", "file_import"}:
                    key = (tool_name, str(args.get("agent", "")), str(args.get("path", "")),
                           str(args.get("dest", "")))
                    details = result if isinstance(result, dict) else {}
                    if not observation.get("success") and (
                        details.get("error_code") in {"canonical_hash_mismatch", "destination_changed"}
                        or args.get("expected_sha256") is not None
                    ):
                        integrity_failures[key] = {"tool": tool_name, "agent": args.get("agent"),
                                                   "path": args.get("path"), "dest": args.get("dest"),
                                                   "error_code": details.get("error_code", "integrity_check_failed"),
                                                   "error": observation.get("error", ""),
                                                   "reread_call": details.get("reread_call")}
                    elif (observation.get("success") and isinstance(args.get("expected_sha256"), str)
                          and details.get("sha256") == args["expected_sha256"].lower()):
                        # A text claim or an unpinned read/copy cannot clear the failed operation.
                        integrity_failures.pop(key, None)
                self.tool_events.append({"step": step + 1, "tool": tool_name,
                                         "args": args, "result": observation})
                messages.append({"role": "tool", "tool_call_id": call.get("id", f"{step}-{index}"),
                                 "content": json.dumps(observation, ensure_ascii=False)})
        output = "[max_steps reached] 工具循环达到上限，任务未验证完成。"
        self.unresolved_integrity_errors = list(integrity_failures.values())
        self.last_run_status = "blocked" if integrity_failures else "failed"
        if integrity_failures:
            output = json.dumps({"status": "blocked", "reason": "unresolved_artifact_integrity",
                                 "unresolved": self.unresolved_integrity_errors, "summary": output},
                                ensure_ascii=False)
        self.remember_output(task, output)
        return output
