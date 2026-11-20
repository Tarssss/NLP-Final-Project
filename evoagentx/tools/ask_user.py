"""worker → 用户提问通道：ActionAgent 可向人类请求者发起澄清并拿到答复。

Mid_Test 任务原文明确邀请"向群里提问"，但此前只有 planner 能走 HITL——worker 只能
单方面假设推进（每轮评审都扣分）。本工具把提问做成显式、有次数上限的工具调用，
答复作为工具观察结果回灌进该 worker 的上下文；全部问答经 bus 留痕、经 HITL 记录审计。
"""
from __future__ import annotations

from typing import Any

from pydantic import Field

from .tool import Tool
from ..communication.bus import MessageBus
from ..hitl.hitl import HumanInTheLoop


class AskUserTool(Tool):
    """向人类请求者提问并等待答复；由 AgentManager.start_session 注入 HITL 与总线。"""

    name: str = "ask_user"
    description: str = (
        "就影响方案的关键分歧向人类请求者提问并获得答复（每任务有次数上限，"
        "留给真正影响方向的问题；小歧义请自行按保守假设处理并在交付中登记）。"
        "无 HITL 通道或次数用尽时会明确报错，请改用假设推进并如实标注。"
    )
    inputs: dict[str, dict[str, Any]] = {
        "question": {"type": "string",
                     "description": "面向用户的问题（具体、可回答；附上你建议的默认选项更佳）"},
    }
    required: list[str] | None = ["question"]

    agent_name: str = ""
    hitl: HumanInTheLoop | None = None
    bus: MessageBus | None = None
    max_asks: int = Field(default=6, ge=1, le=20)
    asks_used: int = 0

    def run(self, **kwargs: Any) -> Any:
        question = str(kwargs.get("question", "")).strip()
        if not question:
            raise ValueError("question 不能为空")
        if self.hitl is None:
            raise RuntimeError(
                "当前无 HITL 通道（非交互模式），无法向用户提问："
                "请按保守假设继续，并在交付的假设登记表中标注『未确认』")
        if self.asks_used >= self.max_asks:
            raise RuntimeError(
                f"提问次数已用完（{self.asks_used}/{self.max_asks}）："
                "请基于已有信息与假设继续，并在假设登记表中如实标注")
        if self.bus is not None:
            self.bus.direct(self.agent_name, "human", f"[{self.agent_name} 提问] {question}")
        answer = self.hitl.ask(question, risk_level="low")
        if self.bus is not None:
            self.bus.direct("human", self.agent_name, f"[用户答复] {answer}")
        self.asks_used += 1
        note = "" if answer.strip() else (
            "（用户未答复：请按保守假设继续，并在假设登记表中标注『未确认』）")
        return {"question": question, "answer": answer, "asks_used": f"{self.asks_used}/{self.max_asks}",
                "note": note}
