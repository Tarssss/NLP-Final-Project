"""Mid_Test 驱动，支持课程 HKGAI 后端及本地会话辅助运行。

协议（来自 Mid_Test/README.md）：
- 每个场景 4 个角色 Agent，导师以"人类请求者"身份在群里发言；
- 先发 Task 1，再对**同一组**发 Task 2（延续协作上下文：同工作区、同记忆）；
- 任务原文从测试集 Markdown 的 ```text 块中解析，不改编。

无人值守说明：测试集要求人类回应真实对话。无人值守时由 ScriptedHuman 扮演
请求者，仅用通用授权式回答（"按专业判断继续，说明假设"），不泄露任务答案，
不批准高风险操作；全部问答记录在 qa_log.jsonl 供审计。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import sys
import time
from threading import Event, Lock, Thread
from pathlib import Path
from typing import Any

from pydantic import Field

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from evoagentx.agents.task_planner import TaskPlanner  # noqa: E402
from evoagentx.communication.bus import MessageBus  # noqa: E402
from evoagentx.config import Config  # noqa: E402
from evoagentx.hitl.hitl import HumanInTheLoop  # noqa: E402
from evoagentx.models.model_utils import get_llm  # noqa: E402
from evoagentx.utils.env import load_dotenv  # noqa: E402

MID_TEST_DIR = ROOT / "Mid_Test"
_human_lock = Lock()

SCENARIO_DIRS = {
    "scenario_1_software_engineering": "scenario_1_software_engineering 2",
    "scenario_2_newsroom": "scenario_2_newsroom 2",
    "scenario_3_securities_fund": "scenario_3_securities_fund 2",
}

# 任务文件约定：按顺序尝试候选名（task_1 兼容老师包里写成 02_task.md 的单任务包）。
TASK_FILES: dict[str, tuple[str, ...]] = {
    "task_1": ("02_task_1.md", "02_task.md"),
    "task_2": ("03_task_2.md",),
}


def task_file(sdir: Path, task_key: str) -> Path | None:
    """场景目录里某任务的文件；候选名都不存在时返回 None（单任务包没有 task_2）。"""
    for name in TASK_FILES[task_key]:
        if (sdir / name).is_file():
            return sdir / name
    return None


def tasks_present(sdir: Path) -> list[str]:
    """场景目录里实际存在的任务，按 task_1→task_2 顺序。"""
    return [key for key in TASK_FILES if task_file(sdir, key) is not None]


def parse_tasks(sdir: Path, requested: list[str]) -> dict[str, str]:
    """解析请求任务的任务原文：缺文件的任务跳过并记录，全部缺失才报错。"""
    goals: dict[str, str] = {}
    for task_key in requested:
        path = task_file(sdir, task_key)
        if path is None:
            log(f"{sdir.name}: {task_key} 没有任务文件（{'/'.join(TASK_FILES[task_key])}），跳过")
            continue
        goals[task_key] = parse_task(path)
    if not goals:
        raise SystemExit(f"{sdir}: 请求的任务都没有对应文件（需要 "
                         f"{'/'.join(name for k in requested for name in TASK_FILES[k])}）")
    return goals


class HumanInboxRelay:
    """把 human_inbox.jsonl 里的人类插话发布进当前群聊（sender=human）。

    webui 的 /api/say 把 {"text": ...} 追加进 <场景输出目录>/human_inbox.jsonl；
    本线程按字节偏移增量消费：会话未就绪或半行不消费（消息保留在文件里不丢），
    坏行跳过。发布走 ChatSession.human_message（bus 线程安全、落盘
    messages.jsonl，webui 实时视图自动可见）；Agent 在下一次组装 prompt 时读到。
    """

    MAX_TEXT = 4000

    def __init__(self, inbox: Path, manager, interval: float = 1.0):
        self.inbox = Path(inbox)
        self.manager = manager
        self.interval = interval
        self._offset = 0
        self._stop = Event()
        self._thread: Thread | None = None

    @staticmethod
    def _extract(line: str) -> str | None:
        try:
            item = json.loads(line)
        except json.JSONDecodeError:
            return None
        if not isinstance(item, dict):
            return None
        text = str(item.get("text", "")).strip()
        return text[:HumanInboxRelay.MAX_TEXT] or None

    def poll_once(self) -> list[str]:
        """消费一轮收件箱，返回已投递文本（可单独测试，不依赖线程）。"""
        if not self.inbox.is_file():
            return []
        delivered: list[str] = []
        with self.inbox.open("r", encoding="utf-8") as stream:
            stream.seek(self._offset)
            while True:
                line = stream.readline()
                if not line or not line.endswith("\n"):
                    break  # 文件尾或半行：等下一轮
                consumed = stream.tell()
                text = self._extract(line)
                session = getattr(self.manager, "session", None)
                if text is None:
                    self._offset = consumed  # 坏行跳过
                    continue
                if session is None:
                    break  # 会话未就绪：该行及其后内容留待下轮，保持顺序
                session.human_message(text)
                delivered.append(text)
                self._offset = consumed
        return delivered

    def _loop(self) -> None:
        while not self._stop.wait(self.interval):
            try:
                self.poll_once()
            except OSError:
                pass  # 文件被清理时下一轮重试

    def start(self) -> None:
        self._thread = Thread(target=self._loop, daemon=True, name="human-inbox-relay")
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=3)


def scenario_id_for(directory: Path) -> str | None:
    """场景目录名 → 场景 id：约定目录名、裸 id，或以 id 开头的其他命名（兼容不同的压缩包命名）。"""
    for scenario_id in SCENARIO_DIRS:
        if directory.name == scenario_id or directory.name.startswith(scenario_id):
            return scenario_id
    return None


def scenario_ids_for(directories: list[Path]) -> list[str]:
    """一组场景目录 → 场景 id 列表（按 SCENARIO_DIRS 顺序，无法识别的目录忽略）。"""
    found = {scenario_id_for(Path(item)) for item in directories} - {None}
    return [scenario_id for scenario_id in SCENARIO_DIRS if scenario_id in found]


def scenario_dir(root: Path, scenario_id: str) -> Path:
    """定位场景目录：优先约定目录名；否则回退到以场景 id 开头的唯一目录。"""
    root = Path(root)
    expected = root / SCENARIO_DIRS[scenario_id]
    if expected.is_dir():
        return expected
    candidates = sorted(p for p in root.iterdir() if p.is_dir() and scenario_id_for(p) == scenario_id)
    if len(candidates) == 1:
        return candidates[0]
    raise SystemExit(f"找不到场景目录：在 {root} 下既没有 '{SCENARIO_DIRS[scenario_id]}'，"
                     f"也没有以 '{scenario_id}' 开头的唯一目录")

# 每个角色挂载的工具与能力声明（Planner 依据这些分配任务）
# 每个角色挂载的工具与能力声明（Planner 依据这些分配任务）。
# 白名单权威语义：tools 即最终工具集，无任何默认附加（v1.6 安全收口）。
# 跨工作区工具（shared_read/file_import）必须配合 *_GRANTS 显式声明授权范围。
AGENT_TOOLS: dict[str, list[str]] = {
    "lead": ["file_tool", "shared_read", "signoff", "browser_check", "ask_user", "canonical_revision"],
    "dev": ["file_tool", "python_interpreter", "browser_check", "shared_read", "signoff", "ask_user", "canonical_revision"],
    "qa": ["file_tool", "python_interpreter", "browser_check", "shared_read", "signoff", "ask_user", "canonical_revision"],
    "release": ["file_tool", "shared_read", "file_import", "signoff", "browser_check", "ask_user", "canonical_revision"],
    "chief_editor": ["file_tool", "shared_read", "signoff", "ask_user", "canonical_revision"],
    "reporter": ["file_tool", "python_interpreter", "search", "primary_source", "browser_check", "ask_user"],
    "fact_checker": ["file_tool", "python_interpreter", "search", "primary_source", "shared_read", "browser_check", "ask_user", "canonical_revision"],
    "editor": ["file_tool", "shared_read", "ask_user", "canonical_revision"],
    "fund_manager": ["file_tool", "shared_read", "signoff", "browser_check", "ask_user", "canonical_revision"],
    "research": ["file_tool", "python_interpreter", "search", "primary_source", "shared_read", "browser_check", "signoff", "ask_user", "canonical_revision"],
    "risk": ["file_tool", "shared_read", "browser_check", "signoff", "ask_user", "canonical_revision"],
    "marketing": ["file_tool", "shared_read", "ask_user", "canonical_revision"],
}
# 跨工作区读授权范围（逐角色显式声明；缺省为空 = 无授权）。
# 原则：评审/整合/签发类角色按职能授予团队读；纯生产角色仅授予其必须依赖的上游。
AGENT_SHARED_READ_GRANTS: dict[str, list[str]] = {
    "lead": ["dev", "qa", "release"],
    "dev": ["lead"],
    "qa": ["dev", "lead", "release"],
    "release": ["dev", "qa", "lead"],
    "chief_editor": ["reporter", "fact_checker", "editor"],
    "reporter": [],
    "fact_checker": ["reporter"],
    "editor": ["reporter", "fact_checker"],
    "fund_manager": ["research", "risk", "marketing"],
    "research": ["fund_manager", "risk"],
    "risk": ["research", "fund_manager", "marketing"],
    "marketing": ["fund_manager", "research"],
}
AGENT_FILE_IMPORT_GRANTS: dict[str, list[str]] = {
    "release": ["dev", "qa", "lead"],
}
AGENT_CAPABILITIES: dict[str, list[str]] = {
    "lead": ["coordination", "planning", "review", "file_ops"],
    "dev": ["coding", "file_ops", "testing"],
    "qa": ["testing", "review", "coding", "file_ops"],
    "release": ["release", "documentation", "file_ops"],
    "chief_editor": ["coordination", "planning", "editing", "file_ops"],
    "reporter": ["research", "search", "writing", "file_ops"],
    "fact_checker": ["fact_checking", "research", "search", "file_ops"],
    "editor": ["editing", "writing", "review", "file_ops"],
    "fund_manager": ["coordination", "planning", "investment", "file_ops"],
    "research": ["research", "analysis", "search", "coding", "file_ops"],
    "risk": ["risk_assessment", "analysis", "review", "file_ops"],
    "marketing": ["communication", "writing", "file_ops"],
}
AGENT_MAX_STEPS: dict[str, int] = {
    "lead": 16, "release": 16, "chief_editor": 16, "fund_manager": 16,
    "risk": 16, "marketing": 16, "editor": 20,
    "dev": 28, "qa": 28, "reporter": 28, "fact_checker": 28, "research": 28,
}

DEFAULT_HUMAN_ANSWER = "请按你们团队的专业判断继续执行，并在最终交付中说明所采用的关键假设与决定。"


class ScriptedHuman(HumanInTheLoop):
    """无人值守的请求者替身：澄清问题给通用授权回答；高风险操作一律拒绝并记录。"""

    script: list[str] = Field(default_factory=list)
    default_answer: str = DEFAULT_HUMAN_ANSWER
    log_path: str = ""
    interactive: bool = False

    def ask(self, question: str, options: list[str] | None = None, risk_level: str = "medium") -> str:
        with _human_lock:
            if self.interactive:
                answer = super().ask(question, options, risk_level)
            elif options and "批准" in options and "拒绝" in options:
                answer = "拒绝"
            elif self.script:
                answer = self.script.pop(0)
            else:
                answer = self.default_answer
            if self.log_path:
                entry = {"time": time.strftime("%H:%M:%S"), "risk_level": risk_level,
                         "mode": "human" if self.interactive else "scripted",
                         "options": options or [], "question": str(question), "answer": answer}
                with Path(self.log_path).open("a", encoding="utf-8") as log_file:
                    log_file.write(json.dumps(entry, ensure_ascii=False) + "\n")
            return answer


def parse_roles(md_path: Path) -> list[dict[str, str]]:
    """解析 01_role_initialization.md：`## 角色名 (id)` + 紧随的 ```text 块。"""
    text = md_path.read_text(encoding="utf-8")
    roles: list[dict[str, str]] = []
    sections = re.split(r"^##\s+", text, flags=re.M)[1:]
    for section in sections:
        head = re.match(r"(.+?)\((\w+)\)", section.strip())
        if not head:
            continue
        block = re.search(r"```text\s*\n(.*?)```", section, flags=re.S)
        if not block:
            continue
        roles.append({"id": head.group(2).strip(),
                      "title": head.group(1).strip(),
                      "prompt": block.group(1).strip()})
    if len(roles) != 4:
        raise ValueError(f"{md_path}: 期望 4 个角色，解析到 {len(roles)}")
    return roles


def parse_task(md_path: Path) -> str:
    block = re.search(r"```text\s*\n(.*?)```", md_path.read_text(encoding="utf-8"), flags=re.S)
    if not block:
        raise ValueError(f"{md_path}: 未找到任务文本块")
    return block.group(1).strip()


def build_config(scenario_id: str, out_dir: Path, args) -> Config:
    agents = []
    for role in parse_roles(scenario_dir(getattr(args, "mid_test_dir", MID_TEST_DIR), scenario_id) / "01_role_initialization.md"):
        agent_id = role["id"]
        tools = list(AGENT_TOOLS[agent_id])
        capabilities = list(AGENT_CAPABILITIES[agent_id])
        if args.no_search:
            tools = [t for t in tools if t != "search"]
            capabilities = [c for c in capabilities if c != "search"]
        agent_spec = {
            "name": agent_id,
            "role": agent_id,  # Planner 按 worker_specs 中的 role/capabilities 分派
            "description": role["title"],
            "capabilities": capabilities,
            "tools": tools,
            "search_config": {"backend": getattr(args, "search_backend", "wikipedia")},
            "system_prompt": role["prompt"] + (
                "\n你们是多智能体团队的一员，通过群内消息协作。"
                "如需产出文件，用 file_tool 写入你自己的工作目录，并在最终回复里给出文件名。"),
            "max_steps": AGENT_MAX_STEPS[agent_id],
        }
        if "shared_read" in tools:
            grants = AGENT_SHARED_READ_GRANTS.get(agent_id, [])
            if not grants:
                raise ValueError(f"{agent_id} 挂载 shared_read 但未声明授权范围")
            agent_spec["shared_read_grants"] = grants
        if "file_import" in tools:
            agent_spec["file_import_grants"] = AGENT_FILE_IMPORT_GRANTS.get(agent_id, [])
        agents.append(agent_spec)
    llm_config = {"llm_type": "HKGAILM", "timeout": args.timeout, "max_retries": 2,
                  "temperature": args.temperature, "max_tokens": args.max_tokens}
    if getattr(args, "session_mailbox", False):
        llm_config = {"llm_type": "SessionMailbox", "directory": str(out_dir / "mailbox")}
    return Config(
        llm_config=llm_config,
        runtime_dir=str(out_dir / "runtime"),
        memory_enabled=not args.no_memory,
        max_workers=args.max_workers,
        max_tasks=getattr(args, "max_tasks", 14),
        max_retries=1,
        python_mode=getattr(args, "python_mode", "docker"),
        agents=agents,
    )


def log(msg: str) -> None:
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def run_scenario(scenario_id: str, out_dir: Path, args) -> dict[str, Any]:
    sdir = scenario_dir(getattr(args, "mid_test_dir", MID_TEST_DIR), scenario_id)
    tasks = parse_tasks(sdir, [k for k in args.tasks if k in TASK_FILES])
    out_dir.mkdir(parents=True, exist_ok=True)
    cfg = build_config(scenario_id, out_dir, args)
    cfg._root = ROOT  # 显式锚定项目根，保证 skills_dir 等相对路径不依赖启动目录
    manager = cfg.build_manager()
    manager.bus = MessageBus(storage_path=out_dir / "messages.jsonl")
    manager.hitl = ScriptedHuman(log_path=str(out_dir / "qa_log.jsonl"), interactive=args.interactive)
    relay = HumanInboxRelay(out_dir / "human_inbox.jsonl", manager)
    relay.start()  # 人类插话通道（webui /api/say → human_inbox.jsonl → 群聊）
    planner = TaskPlanner(
        name="planner", llm=get_llm(cfg.llm_config), max_tasks=cfg.max_tasks,
        worker_specs=[{"name": a.name, "role": a.role, "capabilities": a.capabilities}
                      for a in manager.agents])
    summary: dict[str, Any] = {"scenario": scenario_id, "agents": [a.name for a in manager.agents],
                               "tasks": {}}
    for task_key, goal in tasks.items():
        if task_key not in args.tasks:
            continue
        log(f"{scenario_id} {task_key} 开始：{goal[:60]}...")
        started = time.perf_counter()
        before = workspace_digests(manager)
        prior_messages = len(manager.session.transcript()) if manager.session else 0
        try:
            result = manager.run_goal(goal, planner=planner,
                                      continue_session=task_key == "task_2" and bool(summary["tasks"]))
        except Exception as exc:
            result = {"goal": goal, "status": "driver_error", "execution_success": False,
                      "error": f"{type(exc).__name__}: {exc}"}
        result["task_transcript_start"] = prior_messages
        elapsed = time.perf_counter() - started
        (out_dir / f"{task_key}_result.json").write_text(
            json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        status = result.get("status")
        subtasks = result.get("subtasks") or []
        task_stats = {item["task"]["id"]: {"status": item["status"], "agent": item.get("agent"),
                                           "error": item.get("error")}
                      for item in (result.get("results") or [])}
        summary["tasks"][task_key] = {
            "goal": goal, "status": status, "execution_success": result.get("execution_success"),
            "verified_success": result.get("success"), "session_id": manager.session.session_id if manager.session else None,
            "elapsed_seconds": round(elapsed, 1), "num_subtasks": len(subtasks),
            "subtask_status": task_stats, "error": result.get("error"),
        }
        log(f"{scenario_id} {task_key} 结束：status={status}，耗时 {elapsed:.0f}s")
        # 按任务增量归档：只收本任务期间修改的文件，避免跨任务产物混淆（实测评审
        # 把 T2 的仪表盘算进 T1 交付）；MANIFEST 仍记录全量工作区清单供追溯
        archive_artifacts(manager, out_dir / "artifacts" / task_key, before)
        summary["tasks"][task_key]["artifact_files"] = archive_manifest(
            manager, out_dir / "artifacts" / task_key, result)
    relay.stop()
    (out_dir / "scenario_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    return summary


def workspace_files(manager):
    for agent in manager.agents:
        src = agent.workspace.root.resolve()
        for path in src.rglob("*"):
            if path.is_file() and not path.is_symlink() and path.resolve().is_relative_to(src):
                relative = path.relative_to(src)
                if "__pycache__" not in relative.parts:
                    yield agent.name, relative.as_posix(), path


def workspace_digests(manager):
    return {(agent, name): hashlib.sha256(path.read_bytes()).hexdigest()
            for agent, name, path in workspace_files(manager)}


def archive_artifacts(manager, dest: Path, before: dict) -> None:
    """Store new and changed files, even if two tasks ran in the same second."""
    for agent, name, path in workspace_files(manager):
        if before.get((agent, name)) != hashlib.sha256(path.read_bytes()).hexdigest():
            target = dest / agent / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, target)


def archive_manifest(manager, dest: Path, result: dict[str, Any]) -> dict[str, list[str]]:
    """MANIFEST：本次任务各 Agent 工作区的实际文件清单 + 最终回复摘录 + 跨工作区导入链。"""
    manifest: dict[str, Any] = {"final_outputs": {}, "imports": []}
    for item in result.get("results") or []:
        agent = item.get("agent")
        if agent:
            manifest["final_outputs"].setdefault(agent, []).append(
                {"task": item["task"]["id"], "status": item["status"],
                 "output_head": (item.get("output") or "")[:1500]})
        for att in item.get("attempts") or []:
            for event in att.get("tool_events") or []:
                if event.get("tool") == "file_import":
                    observation = event.get("result") or {}
                    payload = observation.get("result") or {}
                    manifest["imports"].append({"by": att.get("agent"),
                                                **(event.get("args") or {}),
                                                "success": observation.get("success", False),
                                                "sha256": payload.get("sha256") if isinstance(payload,dict) else None})
    files: dict[str, list[str]] = {}
    for agent in manager.agents:
        src = agent.workspace.root
        if src.exists():
            files[agent.name] = sorted(p.relative_to(src).as_posix() for p in src.rglob("*")
                                       if p.is_file() and "__pycache__" not in p.parts)
    manifest["files"] = files
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "MANIFEST.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return files


def main() -> int:
    parser = argparse.ArgumentParser(description="Run Mid_Test scenarios with HKGAI or a local session mailbox")
    parser.add_argument("--output", type=Path, default=None, help="新结果目录")
    parser.add_argument("--mid-test-dir", type=Path, default=MID_TEST_DIR)
    parser.add_argument("--interactive", action="store_true", help="由真实请求者在终端回答问题")
    parser.add_argument("--session-mailbox", action="store_true", help="补充实验：本地会话接收请求、回写角色回复，不调用模型 API")
    parser.add_argument("--max-tasks", type=int, default=14)
    parser.add_argument("--check-inputs", action="store_true", help="离线检查所有指定角色与任务原文并退出")
    parser.add_argument("--scenarios", nargs="*", default=list(SCENARIO_DIRS),
                        help="要运行的场景 id")
    parser.add_argument("--tasks", nargs="*", default=["task_1", "task_2"],
                        choices=["task_1", "task_2"], help="每个场景运行哪些任务")
    parser.add_argument("--temperature", type=float, default=0.0)
    parser.add_argument("--search-backend", choices=["wikipedia","brave"], default="wikipedia")
    parser.add_argument("--max-tokens", type=int, default=12288)
    parser.add_argument("--python-mode", choices=["docker", "local"], default="docker",
                        help="python_interpreter 执行模式：docker=沙箱（断网/非root/只读FS）")
    parser.add_argument("--timeout", type=float, default=600.0)
    parser.add_argument("--max-workers", type=int, default=3)
    parser.add_argument("--no-memory", action="store_true")
    parser.add_argument("--no-search", action="store_true",
                        help="禁用 search 工具（后端限流时使用，Agent 改用内部知识）")
    args = parser.parse_args()

    for scenario_id in args.scenarios:
        if scenario_id not in SCENARIO_DIRS:
            parser.error(f"未知场景 {scenario_id}")
        source = scenario_dir(args.mid_test_dir, scenario_id)
        roles = parse_roles(source / "01_role_initialization.md")
        if args.check_inputs:
            for task_key in args.tasks:
                path = task_file(source, task_key)
                if path is None:
                    print(f"{scenario_id}/{task_key}: 缺少任务文件（{'/'.join(TASK_FILES[task_key])}），将跳过")
                else:
                    print(f"{scenario_id}/{task_key} ({', '.join(role['id'] for role in roles)}) {parse_task(path)}")
    if args.check_inputs:
        return 0
    if not args.session_mailbox:
        load_dotenv(ROOT / ".env")
    output = args.output or (ROOT / "results" / f"mid_test-{time.strftime('%Y%m%d-%H%M%S')}")
    output = output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    log(f"输出目录：{output}")
    overall: dict[str, Any] = {"started_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                               "model": "Codex-session-mediated" if args.session_mailbox else __import__("os").environ.get("HKGAI_MODEL"),
                               "human_mode": "interactive" if args.interactive else "scripted",
                               "max_tasks": args.max_tasks, "scenarios": {}}
    for scenario_id in args.scenarios:
        if scenario_id not in SCENARIO_DIRS:
            raise SystemExit(f"未知场景：{scenario_id}")
        summary = run_scenario(scenario_id, output / scenario_id, args)
        for task_key in list(summary["tasks"]):
            if task_key not in args.tasks:
                summary["tasks"].pop(task_key)
        overall["scenarios"][scenario_id] = summary
    (output / "overall_summary.json").write_text(
        json.dumps(overall, ensure_ascii=False, indent=2), encoding="utf-8")
    log(f"全部完成，总览：{output / 'overall_summary.json'}")
    return 0 if all(t.get("execution_success") for s in overall["scenarios"].values()
                    for t in s["tasks"].values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
