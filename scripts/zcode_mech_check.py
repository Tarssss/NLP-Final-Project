"""跨运行机械检查工具：对归档的预订系统/仪表盘/投资数字做快速验证。

用法: python zcode_mech_check.py <run_dir> <scenario> <task_dir_name>
输出: 每项检查 ✓/✗ 与证据摘要。
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
import time
import urllib.request
import urllib.error
from pathlib import Path


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:12]


def find_canonical(run_dir: Path, scenario: str, task: str) -> Path | None:
    base = run_dir / scenario / "artifacts" / task
    if not base.exists():
        return None
    for sub in ("dev", "research", "fund_manager", "reporter"):
        d = base / sub
        if d.exists():
            apps = list(d.rglob("app.py")) + list(d.rglob("server.py"))
            if apps:
                return apps[0].parent
    return None


def find_id(obj: Any) -> str | None:
    """在任意嵌套结构中找 booking_id/id 字段。"""
    if isinstance(obj, dict):
        for key in ("booking_id", "id"):
            if isinstance(obj.get(key), str):
                return obj[key]
        for value in obj.values():
            found = find_id(value)
            if found:
                return found
    if isinstance(obj, list):
        for value in obj:
            found = find_id(value)
            if found:
                return found
    return None


def booking_checks(app_dir: Path) -> list[tuple[str, bool, Any]]:
    data_file = app_dir / "data.json"
    if data_file.exists():
        data_file.unlink()
    proc = subprocess.Popen([sys.executable, str(app_dir / "app.py")],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    checks: list[tuple[str, bool, Any]] = []
    try:
        time.sleep(2)
        BASE = "http://127.0.0.1:8000"

        def post(payload, path="/api/bookings"):
            req = urllib.request.Request(BASE + path, method="POST",
                                         data=json.dumps(payload).encode(),
                                         headers={"Content-Type": "application/json"})
            try:
                with urllib.request.urlopen(req, timeout=10) as r:
                    return r.status, json.load(r)
            except urllib.error.HTTPError as e:
                return e.code, json.load(e)

        def get(path):
            try:
                with urllib.request.urlopen(BASE + path, timeout=10) as r:
                    return r.status, json.load(r)
            except urllib.error.HTTPError as e:
                return e.code, None

        rooms = get("/api/rooms")[1]
        # 兼容两种 API 形状：{"rooms": [...]} 或直接 [...]
        room_list = (rooms.get("rooms") if isinstance(rooms, dict) else rooms) or []
        room_id = None
        for r in room_list:
            if isinstance(r, dict):
                room_id = next((str(r[k]) for k in ("room_id", "id", "room", "name")
                                if r.get(k) is not None), None)
            elif isinstance(r, str):
                room_id = r
            if room_id:
                break
        if room_id is None:
            return [("服务起动", False, f"无法从房间列表取得 id: {str(rooms)[:120]}")]
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(2) as ex:
            rs = list(ex.map(lambda i: post({"room_id": room_id, "date": "2026-12-01",
                                             "start_time": "10:00", "end_time": "11:00",
                                             "user_name": f"u{i}", "title": "m"}), [1, 2]))
        codes = sorted(c for c, _ in rs)
        checks.append(("并发抢订互斥", codes in ([200, 409], [201, 409]), codes))
        c, _ = post({"room_id": room_id, "date": "2026-12-01", "start_time": "11:00",
                     "end_time": "12:00", "user_name": "u", "title": "adj"})
        checks.append(("相邻时段放行", c in (200, 201), c))
        c, _ = post({"room_id": room_id, "date": "2026-12-01", "start_time": "09:00",
                     "end_time": "08:30", "user_name": "u", "title": "bad"})
        checks.append(("非法时段拒绝", c == 400, c))
        c, book = post({"room_id": room_id, "date": "2026-12-02", "start_time": "10:00",
                        "end_time": "11:00", "user_name": "u", "title": "cancel-me"})
        bid = find_id(book)
        checks.append(("创建预订", c in (200, 201) and isinstance(bid, str) and bool(bid), c))
        if isinstance(bid, str) and bid:
            c, _ = post({}, f"/api/bookings/{bid}/cancel")
            checks.append(("取消", c in (200, 201), c))
            c, _ = post({"room_id": room_id, "date": "2026-12-02", "start_time": "10:00",
                         "end_time": "11:00", "user_name": "u2", "title": "reuse"})
            checks.append(("取消后复用", c in (200, 201), c))
        c, dash = get("/api/dashboard")
        checks.append(("仪表盘 API", c == 200, c))
    finally:
        proc.terminate()
    return checks


def hash_consistency(run_dir: Path, scenario: str, task: str, filename: str) -> list[tuple[str, bool, Any]]:
    base = run_dir / scenario / "artifacts" / task
    files = sorted(base.rglob(filename))
    if len(files) < 2:
        return [(f"{filename} 副本数", None, len(files))]
    hashes = {sha(f): [str(p.relative_to(base)) for p in files if sha(p) == sha(f)]
              for f in files}
    groups = list(hashes.values())
    checks = [(f"{filename} 哈希分组 ({len(groups)} 组/{len(files)} 副本)", True,
               [g[0] for g in groups])]
    dev_hash = next((sha(f) for f in files if "/dev/" in str(f)), None)
    pkg = base / "release" / "final_package" / filename
    if pkg.exists() and dev_hash:
        pkg_hash = sha(pkg)
        checks.append((f"打包副本==dev正本 ({filename})", pkg_hash == dev_hash,
                       f"pkg:{pkg_hash[:8]} dev:{dev_hash[:8]}"))
    return checks


def allocation_sum(run_dir: Path, scenario: str, task: str, proposal_glob: str = "*proposal*.md") -> list[tuple[str, bool, Any]]:
    base = run_dir / scenario / "artifacts" / task
    files = list(base.rglob(proposal_glob))
    if not files:
        return [("配置文件", False, "未找到")]
    text = files[0].read_text(encoding="utf-8")
    pcts = [float(p) for p in re.findall(r"(\d+(?:\.\d+)?)\s*%", text)]
    # 取前 8 个百分比尝试加总（多数配置在文件前部）
    window_best = None
    for start in range(min(4, len(pcts))):
        for length in (5, 6, 7, 8):
            window = pcts[start:start + length]
            if abs(sum(window) - 100) < 0.5:
                window_best = (start, length, sum(window))
                break
        if window_best:
            break
    if window_best:
        return [("配置加总=100%", True, f"{window_best[2]:.1f}% (起点{window_best[0]}, {window_best[1]}项)")]
    return [("配置加总=100%", False, f"未找到加总为100的配置窗口; 前10个: {pcts[:10]}")]


def main():
    run_dir = Path(sys.argv[1]).resolve()
    scenario = sys.argv[2]
    tasks = sys.argv[3:] or ["task_1", "task_2"]
    print(f"== 机械检查: {run_dir.name}/{scenario} ==")
    for task in tasks:
        print(f"-- {task} --")
        canonical = find_canonical(run_dir, scenario, task)
        if scenario.startswith("scenario_1") and canonical:
            for name, ok, detail in booking_checks(canonical):
                print(("  ✓" if ok else "  ✗"), name, "|", detail)
        if scenario.startswith("scenario_3") and task == "task_1":
            for name, ok, detail in allocation_sum(run_dir, scenario, task):
                print(("  ✓" if ok else "  ✗"), name, "|", detail)
        for filename in ("app.py", "index.html", "server.py", "slides.html"):
            for name, ok, detail in hash_consistency(run_dir, scenario, task, filename):
                if detail not in (0, None) or ok is not None:
                    print(("  ·" if ok is None else ("  ✓" if ok else "  ✗")), name, "|", detail)


if __name__ == "__main__":
    main()
