"""真实浏览器验证工具：用 Playwright(Chromium) 打开页面、真实渲染并截图。

QA/开发用它完成"无真实浏览器执行"做不到的验收：DOM 真实渲染、localStorage 持久化、
CSS 视觉状态、console 错误捕获与截图存证。Playwright 未安装时报清晰错误，
不静默降级为模拟验证（实测教训：模拟 DOM 验证曾让渲染类缺陷全部逃逸）。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from .tool import Tool
from ..utils.workspace import AgentWorkspace


class BrowserCheckTool(Tool):
    """打开页面 → 真实渲染 → 可选执行交互脚本 → 截图 + console 错误 + 页面摘要。"""

    name: str = "browser_check"
    description: str = (
        "用真实 Chromium 渲染页面并截图存证：捕获 console 错误、页面标题、DOM 大小与加载耗时。"
        "url 支持 file:// 或 http(s)。screenshot 是相对你工作目录的保存路径（.png）。"
        "actions 为可选的页面内 JS（在渲染后执行，可用于点击/填表/读取 localStorage 再截图）。"
    )
    inputs: dict[str, dict[str, Any]] = {
        "url": {"type": "string", "description": "file:// 路径或 http(s) 地址"},
        "screenshot": {"type": "string", "description": "截图保存路径（相对当前 Agent 工作目录）"},
        "wait_ms": {"type": "string", "description": "页面加载后等待毫秒数，默认 1500"},
        "actions": {"type": "string", "description": "可选：页面内执行的 JS 表达式或语句"},
    }
    required: list[str] | None = ["url", "screenshot"]

    workspace: Path = Path("workspaces/default")

    def run(self, **kwargs: Any) -> Any:
        try:
            from playwright.sync_api import sync_playwright
        except ImportError as exc:
            raise RuntimeError(
                "playwright 未安装，无法做真实浏览器验证（不得用模拟结果替代）："
                "uv pip install playwright && .venv/bin/python -m playwright install chromium"
            ) from exc

        url = kwargs["url"]
        screenshot_rel = kwargs["screenshot"]
        wait_ms = int(kwargs.get("wait_ms") or 1500)
        actions = kwargs.get("actions") or ""
        target = AgentWorkspace(root=self.workspace).resolve(screenshot_rel)
        target.parent.mkdir(parents=True, exist_ok=True)

        console_errors: list[str] = []
        result: dict[str, Any] = {}
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            try:
                page = browser.new_page(viewport={"width": 1280, "height": 800})
                page.on("console", lambda msg: console_errors.append(f"console.{msg.type}: {msg.text}")
                        if msg.type == "error" else None)
                page.on("pageerror", lambda err: console_errors.append(f"pageerror: {err}"))
                import time as _time
                t0 = _time.perf_counter()
                page.goto(url, wait_until="load", timeout=30000)
                page.wait_for_timeout(wait_ms)
                if actions:
                    page.evaluate(actions)
                    page.wait_for_timeout(500)
                load_ms = round((_time.perf_counter() - t0) * 1000, 1)
                page.screenshot(path=str(target), full_page=True)
                result = {
                    "screenshot": str(target),
                    "title": page.title(),
                    "dom_elements": page.evaluate("document.querySelectorAll('*').length"),
                    "load_ms": load_ms,
                    "localStorage_keys": page.evaluate(
                        "Object.keys(JSON.parse(JSON.stringify(localStorage || {})))"),
                }
            finally:
                browser.close()
        result["console_errors"] = console_errors
        result["note"] = "真实 Chromium 渲染，非模拟" if not console_errors else \
            f"真实渲染，{len(console_errors)} 条 console/page 错误（见 console_errors）"
        return result
