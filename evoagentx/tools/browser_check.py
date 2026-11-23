"""真实浏览器验证工具：用 Playwright(Chromium) 打开页面、真实渲染并截图。

QA/开发用它完成"无真实浏览器执行"做不到的验收：DOM 真实渲染、localStorage 持久化、
CSS 视觉状态、console 错误捕获与截图存证。Playwright 未安装时报清晰错误，
不静默降级为模拟验证（实测教训：模拟 DOM 验证曾让渲染类缺陷全部逃逸）。

URL 策略（隔离边界）：
- file:// 仅允许打开**自己工作区内**的文件（任意本地文件读取是真实泄漏通道）；
- http(s) 仅允许访问 allow_hosts 白名单（默认仅回环 127.0.0.1/localhost，
  供"起本地服务后真实渲染"的场景）；其余一律拒绝。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlparse

from pydantic import Field

from .tool import Tool
from ..utils.workspace import AgentWorkspace

LOOPBACK_HOSTS = {"127.0.0.1", "localhost", "::1"}


class BrowserCheckTool(Tool):
    """打开页面 → 真实渲染 → 可选执行交互脚本 → 截图 + console 错误 + 页面摘要。"""

    name: str = "browser_check"
    description: str = (
        "用真实 Chromium 渲染页面并截图存证：捕获 console 错误、页面标题、DOM 大小与加载耗时。"
        "url 仅支持 file://（限你自己工作区内的文件）与 http(s)://127.0.0.1/localhost"
        "（本地服务联调）；screenshot 是相对你工作目录的保存路径（.png）。"
        "actions 为可选的页面内 JS（在渲染后执行，可用于点击/填表/读取 localStorage 再截图）。"
    )
    inputs: dict[str, dict[str, Any]] = {
        "url": {"type": "string", "description": "file:// 路径（限你自己的工作区）或 http://127.0.0.1:<port> 地址"},
        "screenshot": {"type": "string", "description": "截图保存路径（相对当前 Agent 工作目录）"},
        "wait_ms": {"type": "string", "description": "页面加载后等待毫秒数，默认 1500"},
        "actions": {"type": "string", "description": "可选：页面内执行的 JS 表达式或语句"},
    }
    required: list[str] | None = ["url", "screenshot"]

    workspace: Path = Path("workspaces/default")
    allow_hosts: list[str] = Field(
        default_factory=lambda: ["127.0.0.1", "localhost", "::1"],
        description="http(s) 允许的主机白名单（默认仅回环）")

    def _validate_url(self, url: str) -> str:
        """返回可直接交给 browser 的 URL；越界即拒绝，不做静默改写。"""
        parsed = urlparse(url)
        if parsed.scheme == "file":
            if parsed.netloc not in {"", "localhost"}:
                raise ValueError("file:// 仅支持本机路径")
            target = Path(unquote(parsed.path)).resolve()
            workspace_root = self.workspace.resolve()
            if not target.is_relative_to(workspace_root):
                raise ValueError("file:// 仅允许打开你自己工作区内的文件"
                                 f"（越界: {target}）")
            if not target.is_file():
                raise ValueError(f"file:// 目标不存在: {target}")
            return f"file://{target}"
        if parsed.scheme in {"http", "https"}:
            host = (parsed.hostname or "").lower()
            allowed = {h.lower() for h in self.allow_hosts} | LOOPBACK_HOSTS
            if host not in allowed:
                raise ValueError(
                    f"http(s) 仅允许白名单主机（默认回环 127.0.0.1/localhost），拒绝: {host}"
                    f"（如需访问其他主机，请在 Agent 配置的 browser_allow_hosts 中显式声明）")
            return url
        raise ValueError(f"不支持的 URL 协议: {parsed.scheme or url}"
                         "（仅 file:// 与 http(s)，且 file:// 限你自己工作区）")

    def run(self, **kwargs: Any) -> Any:
        try:
            from playwright.sync_api import sync_playwright
        except ImportError as exc:
            raise RuntimeError(
                "playwright 未安装，无法做真实浏览器验证（不得用模拟结果替代）："
                "uv pip install playwright && .venv/bin/python -m playwright install chromium"
            ) from exc

        url = self._validate_url(str(kwargs["url"]))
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
