"""多智能体系统本地控制台（纯标准库，仅监听 127.0.0.1）。

功能：
- 仪表盘：扫描 results/ 下全部运行，展示任务状态，下钻任务详情与群聊记录；
- 发起新目标：把目标文本交给 agent 团队（main.py run），实时尾随群聊消息。

用法：python webui.py [--port 8766]   浏览器打开 http://127.0.0.1:8766
"""
from __future__ import annotations

import json
import subprocess
import sys
import threading
import time
import uuid
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parent
RESULTS = ROOT / "results"
PORT = 8766
MAX_MESSAGE_TAIL = 400  # 消息尾随条数上限
MAX_TASK_CHARS = 80000  # 任务详情传输上限（transcript 很大时截断）


class Job:
    """发起到 agent 团队的运行任务（进程句柄 + 元信息）。

    kind="goal"     自由目标：main.py run <goal>（通用三人组，消息在 runtime/<id>/）
    kind="scenario" 课程任务包：run_mid_test.py --mid-test-dir <解压目录>
                    （角色由包内 01_role_initialization.md 自动解析，消息在 out_dir/scenario_*/）
    """

    jobs: dict[str, "Job"] = {}
    _lock = threading.Lock()

    def __init__(self, job_id: str, kind: str, label: str, cmd: list[str],
                 out_dir: Path, messages_root: Path, log_path: Path | None = None,
                 cwd: Path | None = None):
        self.job_id = job_id
        self.kind = kind
        self.goal = label
        self.out_dir = out_dir
        self.messages_root = messages_root
        self.log_path = log_path
        self.started_at = time.time()
        self.returncode: int | None = None
        # stdout/stderr 必须在 spawn 前传入——事后赋值无效（实测教训：驱动秒退且零日志）。
        log_handle = None
        if log_path:
            log_path.parent.mkdir(parents=True, exist_ok=True)
            log_handle = open(log_path, "w", encoding="utf-8")
        self.process = subprocess.Popen(
            cmd, cwd=cwd or ROOT, stdout=log_handle or subprocess.DEVNULL,
            stderr=log_handle or subprocess.DEVNULL, start_new_session=True)

    @property
    def alive(self) -> bool:
        return self.returncode is None and self.process.poll() is None

    def poll(self) -> None:
        if self.returncode is None:
            self.returncode = self.process.poll()

    def messages_path(self) -> Path | None:
        """最新的群聊消息文件（启动时间之后产生，取最新）。"""
        if not self.messages_root.is_dir():
            return None
        candidates = [p for p in self.messages_root.rglob("messages.jsonl")
                      if p.stat().st_mtime >= self.started_at - 1]
        return max(candidates, key=lambda p: p.stat().st_mtime) if candidates else None

    def _result_status(self) -> dict[str, Any]:
        """goal 类运行：读取 main.py 的 result.json，暴露 needs_input 时的澄清问题。"""
        path = self.out_dir / "result.json"
        if self.kind != "goal" or not path.is_file():
            return {}
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}
        info: dict[str, Any] = {"result_status": raw.get("status")}
        if raw.get("question"):
            info["question"] = str(raw["question"])[:800]
        return info

    def status(self) -> dict[str, Any]:
        self.poll()
        finished = self.out_dir.joinpath("overall_summary.json").exists() or (
            self.kind == "goal" and (self.out_dir / "result.json").exists())
        state = "completed" if finished else ("running" if self.alive else "failed")
        tasks = []
        if self.out_dir.is_dir():
            for path in sorted(self.out_dir.rglob("task_*_result.json")):
                try:
                    raw = json.loads(path.read_text(encoding="utf-8"))
                except (OSError, ValueError):
                    continue
                tasks.append({"task": f"{path.parent.name}/{path.stem.replace('_result', '')}",
                              "status": raw.get("status", "?")})
        payload = {"job_id": self.job_id, "goal": self.goal[:120], "state": state,
                   "kind": self.kind, "returncode": self.returncode, "tasks": tasks,
                   "elapsed_s": round(time.time() - self.started_at),
                   "out_dir": str(self.out_dir), **self._result_status()}
        if state == "failed" and self.log_path and self.log_path.exists():
            payload["log_tail"] = self.log_path.read_text(encoding="utf-8", errors="replace")[-1500:]
        return payload


def list_runs() -> list[dict[str, Any]]:
    """扫描 results/：每个运行目录解析其全部任务结果。"""
    runs: list[dict[str, Any]] = []
    if not RESULTS.is_dir():
        return runs
    for run_dir in sorted(RESULTS.iterdir(), reverse=True):
        if not run_dir.is_dir():
            continue
        tasks: list[dict[str, Any]] = []
        for result_file in sorted(run_dir.rglob("task_*_result.json")):
            rel = result_file.relative_to(run_dir)
            scenario = str(rel.parent)
            task = result_file.stem.replace("_result", "")
            try:
                raw = json.loads(result_file.read_text(encoding="utf-8"))
                tasks.append({"scenario": scenario, "task": task,
                              "status": raw.get("status", "?"),
                              "elapsed_s": round(raw.get("elapsed_seconds", 0))})
            except (json.JSONDecodeError, OSError):
                continue
        if tasks:
            runs.append({"name": run_dir.name, "tasks": tasks})
    return runs


_DRIVER = None


def _driver():
    """按需加载任务包驱动模块，复用其场景目录约定（避免在 webui 里再维护一份）。"""
    global _DRIVER
    if _DRIVER is None:
        import importlib.util
        spec = importlib.util.spec_from_file_location("nlp_mid_test_driver", ROOT / "scripts" / "run_mid_test.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        _DRIVER = module
    return _DRIVER


def _normalize_path(text: str) -> str:
    """容忍从终端粘贴的路径：两侧引号、反斜杠转义的空格。"""
    text = text.strip()
    if len(text) >= 2 and text[0] == text[-1] and text[0] in "\"'":
        text = text[1:-1]
    return text.replace("\\ ", " ").strip()


def locate_test_package(src: Path) -> tuple[Path, list[Path]] | None:
    """定位任务包，返回 (测试根目录, 其下的场景目录)；找不到返回 None。

    兼容三种输入：场景文件夹本身 / 测试根目录 / 外面多一层包装目录的解压根。
    只向下看两层，不做深递归（避免误填大目录时遍历整棵树）。
    """
    marker = "01_role_initialization.md"
    if (src / marker).is_file():
        return src.parent, [src]
    for parent in (src, *sorted(p for p in src.iterdir() if p.is_dir() and not p.name.startswith("."))):
        found = sorted(d for d in parent.iterdir() if d.is_dir() and (d / marker).is_file())
        if found:
            return parent, found
    return None


def resolve_package(source: str) -> tuple[Path, list[str]]:
    """把用户输入的路径（场景文件夹 / 根目录 / .zip）解析成 (测试根目录, 要跑的场景 id)。

    驱动会在根目录后再拼一层场景目录，所以这里必须传根目录；用户如果直接给了某个
    场景文件夹，就只跑该场景（否则会把包里三个场景全跑一遍）。
    """
    text = _normalize_path(source)
    path = Path(text).expanduser() if text else None
    if path is None or not path.exists():
        raise ValueError(f"路径不存在: {text or '（空）'}")
    src = path.resolve()
    if src.suffix.lower() == ".zip":
        dest = RESULTS / "uploads" / f"{src.stem}-{time.strftime('%H%M%S')}"
        dest.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(src) as archive:
            archive.extractall(dest)
        src = dest
    located = locate_test_package(src)
    if not located:
        raise ValueError("路径下未找到任务包结构（需要包含 scenario_*/01_role_initialization.md）；"
                         "请填场景文件夹、解压后的根目录或 .zip")
    test_root, scenario_dirs = located
    scenario_ids = _driver().scenario_ids_for(scenario_dirs)
    if not scenario_ids:
        raise ValueError("场景目录名无法识别（需要以 scenario_1_software_engineering、"
                         "scenario_2_newsroom 或 scenario_3_securities_fund 命名）: "
                         + ", ".join(d.name for d in scenario_dirs))
    return test_root, scenario_ids


def say_to_scenario(job_id: str, text: str, scenario: str | None = None) -> dict[str, Any]:
    """把人类插话追加进运行中任务包的收件箱，驱动轮询后以 human 身份进群聊。

    scenario 缺省时自动选 messages.jsonl 最新（即最近发言）的场景目录；目标目录
    只能是 out_dir 下已存在的子目录，无路径拼接风险。
    """
    job = Job.jobs.get(job_id)
    if job is None:
        raise ValueError(f"未知 job_id: {job_id}")
    if job.kind != "scenario":
        raise ValueError("只有课程任务包运行支持群聊插话；自由目标请把要求写进目标重新发起")
    text = text.strip()[:4000]
    if not text:
        raise ValueError("消息不能为空")
    root = job.out_dir
    if not root.is_dir():
        raise ValueError("运行目录尚未创建，请等运行开始后再发言")
    scenario_dirs = [p for p in root.iterdir() if p.is_dir()]
    if scenario:
        if scenario not in {p.name for p in scenario_dirs}:
            raise ValueError(f"未知场景目录: {scenario}")
        target = root / scenario
    else:
        speaking = [p for p in scenario_dirs if (p / "messages.jsonl").is_file()]
        if not speaking:
            raise ValueError("还没有场景开始发言，请等群聊出现后再发送")
        target = max(speaking, key=lambda p: (p / "messages.jsonl").stat().st_mtime)
    inbox = target / "human_inbox.jsonl"
    with inbox.open("a", encoding="utf-8") as stream:
        stream.write(json.dumps({"text": text}, ensure_ascii=False) + "\n")
    return {"ok": True, "job_id": job_id, "scenario": target.name,
            "inbox": str(inbox), "driver_hint": "驱动每秒轮询收件箱，Agent 在下一个任务步骤可见"}


def start_goal_job(goal: str) -> Job:
    """自由目标：交给 configs/default.yaml 里的通用团队（main.py run）。"""
    job_id = f"webui-{time.strftime('%H%M%S')}-{uuid.uuid4().hex[:6]}"
    out_dir = RESULTS / f"webui-{job_id}"
    job = Job(job_id, "goal", goal[:500],
              [sys.executable, "-X", "utf8", "main.py", "run", goal,
               "--output", str(out_dir / "result.json")],
              out_dir, ROOT / "runtime", log_path=RESULTS / f"webui-{job_id}.driver.log")
    with Job._lock:
        Job.jobs[job_id] = job
    return job


def available_tasks(test_root: Path, scenario_ids: list[str]) -> list[str]:
    """包内实际存在的任务（各选中场景取并集）：单任务包只有 task_1，不要求 03_task_2.md。"""
    driver = _driver()
    present: set[str] = set()
    for scenario_id in scenario_ids:
        present.update(driver.tasks_present(driver.scenario_dir(test_root, scenario_id)))
    return [key for key in ("task_1", "task_2") if key in present]


def start_package_job(test_root: Path, scenario_ids: list[str], tasks: list[str]) -> Job:
    """课程任务包：角色由包内 01_role_initialization.md 自动解析建队。"""
    job_id = f"pkg-{time.strftime('%H%M%S')}-{uuid.uuid4().hex[:6]}"
    out_dir = RESULTS / f"webui-{job_id}"
    # 不预建 out_dir：驱动以 exist_ok=False 建目录，预建会让它启动即崩溃。
    cmd = [sys.executable, "-X", "utf8", str(ROOT / "scripts" / "run_mid_test.py"),
           "--mid-test-dir", str(test_root), "--scenarios", *scenario_ids,
           "--output", str(out_dir), "--temperature", "0", "--max-tokens", "32768",
           "--tasks", *tasks]
    label = f"任务包 {test_root.name} · {' + '.join(scenario_ids)} · {', '.join(tasks)}"
    job = Job(job_id, "scenario", label, cmd, out_dir, out_dir,
              log_path=RESULTS / f"webui-{job_id}.driver.log")
    with Job._lock:
        Job.jobs[job_id] = job
    return job


DASHBOARD_HTML = r"""<!DOCTYPE html>
<html lang="zh"><head><meta charset="utf-8">
<title>Agent 团队控制台</title>
<style>
:root{--bg:#0f1115;--card:#171a21;--fg:#e6e6e6;--dim:#9aa0a6;--ok:#4caf50;--warn:#ffb74d;
--bad:#ef5350;--acc:#7aa2f7}
*{box-sizing:border-box} body{background:var(--bg);color:var(--fg);
font-family:system-ui,-apple-system,"PingFang SC","Microsoft YaHei",sans-serif;margin:0;padding:24px}
h1,h2{font-weight:600} a{color:var(--acc);text-decoration:none} a:hover{text-decoration:underline}
.card{background:var(--card);border-radius:10px;padding:16px 20px;margin-bottom:18px}
table{width:100%;border-collapse:collapse;font-size:14px}
th,td{text-align:left;padding:6px 10px;border-bottom:1px solid #262b36}
th{color:var(--dim);font-weight:500}
.badge{display:inline-block;padding:2px 10px;border-radius:10px;font-size:12px}
.b-completed{background:#1b3a24;color:var(--ok)} .b-failed{background:#3a1b1b;color:var(--bad)}
.b-running{background:#3a321b;color:var(--warn)} .b-conditional{background:#3a2f1b;color:var(--warn)}
.b-needs_input,.b-blocked,.b-driver_error{background:#3a321b;color:var(--warn)}
input,select,textarea{background:#0c0e12;color:var(--fg);border:1px solid #2a2f3a;
border-radius:6px;padding:8px;width:100%;font-size:14px}
textarea{min-height:70px;resize:vertical}
input[type=checkbox]{width:auto;padding:0;margin-right:4px;accent-color:var(--acc)}
button{background:var(--acc);color:#0b1020;border:0;border-radius:6px;padding:9px 22px;
font-size:14px;font-weight:600;cursor:pointer} button:disabled{opacity:.5}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:18px}
pre{background:#0c0e12;border-radius:8px;padding:12px;overflow:auto;max-height:420px;
font-size:12px;white-space:pre-wrap;word-break:break-all}
.msg{border-left:3px solid #2a2f3a;padding:4px 10px;margin:6px 0;font-size:13px}
.msg .who{color:var(--acc);font-weight:600}
.small{color:var(--dim);font-size:12px}
</style></head><body>
<h1>Agent 团队控制台 <span class="small">v1.7.1 · 仅监听 127.0.0.1</span></h1>

<div class="card">
  <h2>给 agent 团队发起新目标</h2>
  <div class="grid">
    <div>
      <textarea id="goal" placeholder="用自然语言描述目标，例如：编写统计单词频率的程序，并通过边界测试验证"></textarea>
      <div class="small" style="margin-top:6px">目标将交给 planner 分解，多角色协作完成（HKGAI 真实调用）。</div>
    </div>
    <div>
      <div class="small" style="margin-top:10px">执行模式由 configs/default.yaml 控制
      （当前默认 docker 沙箱）。</div>
      <button style="margin-top:14px;width:100%" id="launchBtn" onclick="launch()">发起到团队</button>
    </div>
  </div>
</div>

<div class="card">
  <h2>运行课程任务包（老师发的 zip / 解压后的文件夹）</h2>
  <input id="pkgPath" placeholder="粘贴路径：某个场景文件夹、解压后的根目录，或 .zip">
  <div style="margin-top:10px;display:flex;gap:14px;align-items:center;flex-wrap:wrap">
    <label><input type="checkbox" id="t1" checked> Task 1</label>
    <label><input type="checkbox" id="t2"> Task 2</label>
    <button onclick="launchPkg()">运行任务包</button>
  </div>
  <div class="small" style="margin-top:8px">
    角色由包内的 01_role_initialization.md 自动解析建队，<b>不需要</b>粘贴角色定义。
    填<b>场景文件夹</b>就只跑该场景；填<b>根目录或 zip</b>则跑包内全部场景。
    单任务包（只有 02_task_1.md）直接跑即可，页面会按包里实际存在的任务运行。
    单个场景的 Task 1 通常要 10–30 分钟，期间页面每 3 秒刷新群聊。
  </div>
</div>

<div class="card">
  <h2>运行状态与群聊实时消息</h2>
  <div id="jobs"><span class="small">发起任务后，这里每 3 秒刷新：planner 分派、各角色发言。</span></div>
  <div id="liveBox" style="display:none">
    <div id="msgList" style="max-height:480px;overflow:auto"></div>
    <div style="margin-top:10px;display:flex;gap:8px">
      <input id="sayText" style="flex:1" placeholder="以 human 身份对团队发言（Agent 在下一个任务步骤可见）" onkeydown="if(event.key==='Enter')sendSay()">
      <button onclick="sendSay()">发送</button>
    </div>
    <div class="small" style="margin-top:4px">插话写入运行收件箱，驱动每秒轮询并发布进群聊；ask_user 的正式问答仍走 HITL 审批通道。</div>
  </div>
</div>

<div class="card">
  <h2>历史运行（results/）</h2>
  <div id="runs"><span class="small">加载中…</span></div>
</div>

<div class="card" id="detailCard" style="display:none">
  <h2 id="detailTitle">任务详情</h2>
  <div id="detail"></div>
</div>

<script>
let pollTimer = null, pollJob = null;
const esc = s => String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
async function api(path, opts){ const r = await fetch(path, opts); return r.json(); }

async function refreshRuns(){
  const data = await api('/api/runs');
  const el = document.getElementById('runs');
  let html = '<table><tr><th>运行</th><th>任务</th><th>状态</th><th>耗时(s)</th><th>详情</th></tr>';
  for (const run of data.runs)
    for (const t of run.tasks)
      html += `<tr><td>${esc(run.name)}</td><td>${esc(t.scenario)} / ${esc(t.task)}</td>` +
        `<td><span class="badge b-${esc(t.status)}">${esc(t.status)}</span></td><td>${Number(t.elapsed_s)||0}</td>` +
        `<td><a href="#" onclick="showTask('${run.name}','${t.scenario}','${t.task}');return false">查看</a></td></tr>`;
  el.innerHTML = html + '</table>';
}

async function launch(){
  const goal = document.getElementById('goal').value.trim();
  if (!goal) return alert('请输入目标');
  document.getElementById('launchBtn').disabled = true;
  const res = await api('/api/launch', {method:'POST',
    headers:{'Content-Type':'application/json'},
    body: JSON.stringify({goal})});
  document.getElementById('launchBtn').disabled = false;
  if (res.job_id) watchJob(res.job_id); else alert(res.error || '启动失败');
}

async function launchPkg(){
  const source = document.getElementById('pkgPath').value.trim();
  if (!source) return alert('请输入任务包路径（场景文件夹、解压后的根目录或 .zip）');
  const tasks = [];
  if (document.getElementById('t1').checked) tasks.push('task_1');
  if (document.getElementById('t2').checked) tasks.push('task_2');
  if (!tasks.length) return alert('至少选择一个 Task');
  const res = await api('/api/launch_scenario', {method:'POST',
    headers:{'Content-Type':'application/json'},
    body: JSON.stringify({source, tasks})});
  if (res.job_id) { if (res.note) alert(res.note); watchJob(res.job_id); }
  else alert(res.error || '启动失败');
}

function watchJob(jobId){
  pollJob = jobId;
  if (pollTimer) clearInterval(pollTimer);
  pollTimer = setInterval(pollOnce, 3000);
  pollOnce();
  document.getElementById('liveBox').style.display = '';
  document.getElementById('jobs').scrollIntoView({behavior:'smooth', block:'nearest'});
}

async function pollOnce(){
  const jobs = await api('/api/jobs');
  const j = (jobs.jobs || []).find(x => x.job_id === pollJob);
  if (!j){
    clearInterval(pollTimer); pollTimer = null;
    document.getElementById('jobs').innerHTML =
      '<span class="small">这个任务不在当前服务进程里（服务可能重启过），进度请到下方“历史运行”查看。</span>';
    return;
  }
  if (j){
    renderJob(j);
    const msgs = await api('/api/messages?job_id=' + pollJob);
    renderMessages(msgs.messages || []);
    if (j.state !== 'running'){ clearInterval(pollTimer); pollTimer = null; refreshRuns(); }
  }
}

function renderJob(j){
  let html =
    `<span class="badge b-${esc(j.state)}">${esc(j.state)}</span> <b>${esc(j.job_id)}</b>` +
    ` · 已运行 ${Number(j.elapsed_s)||0}s<br>${esc(j.goal)}<br>` +
    `<span class="small">输出目录: ${esc(j.out_dir)}</span>`;
  if (j.tasks && j.tasks.length)
    html += '<div style="margin-top:8px">' + j.tasks.map(t =>
      `<span class="badge b-${esc(t.status)}">${esc(t.task)}: ${esc(t.status)}</span> `).join('') + '</div>';
  if (j.question)
    html += `<div style="margin-top:8px"><b>planner 需要澄清：</b>${esc(j.question)}</div>` +
            `<div class="small">把回答写进目标描述后重新发起，团队就能继续。</div>`;
  if (j.log_tail) html += `<pre>${esc(j.log_tail)}</pre>`;
  document.getElementById('jobs').innerHTML = html;
}

function renderMessages(messages){
  const list = document.getElementById('msgList');
  const atBottom = list.scrollHeight - list.scrollTop - list.clientHeight < 60;
  list.innerHTML = messages.map(m => {
    const who = m.sender === 'human'
      ? '<span class="who" style="color:var(--ok)">' + esc(m.sender) + '</span>'
      : '<span class="who">' + esc(m.sender) + '</span>';
    return `<div class="msg">${who} ` +
      `<span class="small">${esc((m.timestamp||'').slice(11,19))}</span><br>` +
      `${esc(String(m.content).slice(0,600))}</div>`;
  }).join('');
  if (atBottom) list.scrollTop = list.scrollHeight;
}

async function sendSay(){
  const text = document.getElementById('sayText').value.trim();
  if (!text) return alert('请输入发言内容');
  if (!pollJob) return alert('当前没有运行中的任务');
  const res = await api('/api/say', {method:'POST', headers:{'Content-Type':'application/json'},
    body: JSON.stringify({job_id: pollJob, text})});
  if (res.ok) { document.getElementById('sayText').value = ''; pollOnce(); }
  else alert(res.error || '发送失败');
}

async function showTask(run, scenario, task){
  const data = await api(`/api/task?run=${encodeURIComponent(run)}` +
                         `&scenario=${encodeURIComponent(scenario)}&task=${task}`);
  const card = document.getElementById('detailCard'); card.style.display='';
  document.getElementById('detailTitle').textContent = `${scenario} / ${task}`;
  const r = data.result || {};
  let html = `<p><span class="badge b-${esc(r.status||'?')}">${esc(r.status||'?')}</span>` +
    ` <span class="small">耗时 ${(r.elapsed_seconds||0).toFixed(0)}s · 子任务 ${(r.results||[]).length}</span></p>`;
  html += '<h3>子任务</h3><table><tr><th>id</th><th>状态</th><th>agent</th><th>标题</th></tr>';
  for (const x of (r.results||[]))
    html += `<tr><td>${esc(x.task.id)}</td><td>${esc(x.status)}</td><td>${esc(x.agent||'-')}</td><td>${esc(x.task.title)}</td></tr>`;
  html += '</table><h3>群聊记录（最近 80 条，每条截断）</h3><pre>';
  for (const m of (r.transcript||[]).slice(-80))
    html += `[${esc(m.sender)}] ${esc(String(m.content).slice(0,300))}\n\n`;
  html += '</pre>';
  if (data.judge) html += `<h3>judge 评分</h3><pre>${esc(JSON.stringify(data.judge, null, 1))}</pre>`;
  document.getElementById('detail').innerHTML = html;
  card.scrollIntoView({behavior:'smooth'});
}

refreshRuns();
</script></body></html>"""


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):  # 静默默认访问日志
        pass

    def _json(self, payload: Any, status: int = 200):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _html(self, text: str):
        body = text.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/":
            return self._html(DASHBOARD_HTML)
        if path == "/api/runs":
            return self._json({"runs": list_runs()})
        if path == "/api/jobs":
            for job in list(Job.jobs.values()):
                job.poll()
            return self._json({"jobs": [j.status() for j in Job.jobs.values()]})
        if path == "/api/messages":
            qs = parse_qs(urlparse(self.path).query)
            job = Job.jobs.get((qs.get("job_id") or [None])[0])
            messages: list[dict[str, Any]] = []
            if job:
                mp = job.messages_path()
                if mp and mp.exists():
                    for line in mp.read_text(encoding="utf-8", errors="replace").splitlines()[-MAX_MESSAGE_TAIL:]:
                        try:
                            m = json.loads(line)
                            messages.append({"sender": m.get("sender", "?"),
                                             "timestamp": m.get("timestamp", ""),
                                             "content": str(m.get("content", ""))[:2000]})
                        except json.JSONDecodeError:
                            continue
            return self._json({"messages": messages})
        if path == "/api/task":
            qs = parse_qs(urlparse(self.path).query)
            run = (qs.get("run") or [""])[0]
            scenario = (qs.get("scenario") or [""])[0]
            task = (qs.get("task") or [""])[0]
            result_file = RESULTS / run / scenario / f"{task}_result.json"
            payload: dict[str, Any] = {}
            if result_file.exists():
                raw = json.loads(result_file.read_text(encoding="utf-8"))
                if len(json.dumps(raw)) > MAX_TASK_CHARS:
                    raw["transcript"] = raw.get("transcript", [])[-40:]
                payload["result"] = raw
            judge_file = RESULTS / run / "judge_results.json"
            if judge_file.exists():
                try:
                    payload["judge"] = json.loads(judge_file.read_text(encoding="utf-8")).get(
                        f"{scenario}/{task}")
                except Exception:
                    pass
            return self._json(payload)
        self.send_error(404)

    def _read_json(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0"))
        item = json.loads(self.rfile.read(length) or b"{}")
        if not isinstance(item, dict):
            raise ValueError("请求体必须是 JSON 对象")
        return item

    def do_POST(self):
        path = urlparse(self.path).path
        if path not in {"/api/launch", "/api/launch_scenario", "/api/say"}:
            return self.send_error(404)
        try:
            item = self._read_json()
            if path == "/api/launch":
                goal = str(item.get("goal", "")).strip()
                if not goal:
                    return self._json({"error": "goal 不能为空"}, 400)
                return self._json(start_goal_job(goal).status())
            if path == "/api/say":
                raw_scenario = item.get("scenario")
                return self._json(say_to_scenario(str(item.get("job_id", "")),
                                                  str(item.get("text", "")),
                                                  str(raw_scenario) if raw_scenario else None))
            tasks = [t for t in item.get("tasks") or [] if t in ("task_1", "task_2")]
            if not tasks:
                return self._json({"error": "至少选择一个 Task"}, 400)
            test_root, scenario_ids = resolve_package(str(item.get("source", "")))
            present = available_tasks(test_root, scenario_ids)
            if not present:
                return self._json({"error": "包里没有任何任务文件（需要 02_task_1.md 或 03_task_2.md）"}, 400)
            note = None
            if set(tasks) - set(present):
                tasks = present
                note = f"该包只有 {' 和 '.join(present)}，已按实际存在的任务运行"
            return self._json({**start_package_job(test_root, scenario_ids, tasks).status(), "note": note})
        except (ValueError, OSError, zipfile.BadZipFile) as exc:
            return self._json({"error": str(exc) or type(exc).__name__}, 400)
        except Exception as exc:  # 让页面看到失败原因，而不是连接被重置
            return self._json({"error": f"{type(exc).__name__}: {exc}"}, 500)


def main() -> int:
    port = PORT
    if "--port" in sys.argv:
        port = int(sys.argv[sys.argv.index("--port") + 1])
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"Agent 团队控制台: http://127.0.0.1:{port}  (Ctrl+C 停止)", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n已停止")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
