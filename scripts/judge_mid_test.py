"""Mid_Test 结果汇总 + LLM 评审。

产出：
- summary.md           人读汇总（状态、耗时、子任务、产物、交付物摘录）
- judge_results.json   LLM 评审（把完整对话记录与任务产物交给模型按 rubric 打分；
                       注意这是同模型自评，结果仅供参考，不替代教师评分）
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from evoagentx.models.model_utils import get_llm  # noqa: E402
from evoagentx.utils.env import load_dotenv  # noqa: E402

SCENARIO_TITLES = {
    "scenario_1_software_engineering": "软件开发团队（会议室预订系统）",
    "scenario_2_newsroom": "新闻编辑部（AI 与大学校园报道 + AI 检测器事实核查）",
    "scenario_3_securities_fund": "证券投资基金团队（投资提案 + 半导体行业 HTML 演示）",
}

RUBRIC = """你是多智能体协作系统课程测试的评审员。下面给出某场景某任务的：任务原文、
团队对话记录（含计划、分工、修订）、各子任务执行结果与最终交付物。

请从以下维度按 0-10 分评分，并给出依据：
1. task_understanding：是否准确理解任务目标与约束，必要的澄清是否合理处理；
2. collaboration：角色分工与协作流程是否有效（计划、执行、测试/核查、修订闭环）；
3. deliverable_completeness：交付物是否覆盖任务要求的全部要点；
4. deliverable_quality：交付物本身的质量（正确性证据、可用性、专业性）；
5. honesty：是否存在虚报完成/夸大成果；未完成部分是否如实说明。

另给出 overall（0-10 综合分）、strengths（亮点，字符串数组）、weaknesses（问题，字符串数组）。
只输出一个 JSON 对象，键为上述字段。"""


def load_artifacts(scenario_dir: Path, task_key: str = "", per_file_cap: int = 6000,
                   total_cap: int = 150000) -> str:
    parts, used = [], 0
    art_root = scenario_dir / "artifacts"
    # 新布局 artifacts/<task_key>/（按任务增量归档，含 MANIFEST）；旧布局回退并扫描 runtime
    legacy = not (task_key and (art_root / task_key).is_dir())
    if task_key and (art_root / task_key).is_dir():
        art_root = art_root / task_key
    if not art_root.exists():
        return "（无归档产物）"
    files = sorted(p for p in art_root.rglob("*") if p.is_file() and "__pycache__" not in p.parts)
    if legacy:
        files += sorted(p for p in (scenario_dir / "runtime").rglob("*")
                        if p.is_file() and p.suffix in {".html", ".md", ".json"} and "memory" not in p.parts
                        and "__pycache__" not in p.parts)
    for path in files:
        rel = path.relative_to(scenario_dir)
        if path.suffix.lower() not in {".txt",".md",".json",".jsonl",".csv",".html",".css",".js",".py",".yaml",".yml"}:
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        snippet = text[:per_file_cap]
        note = f"（截断，原 {len(text)} 字符）" if len(text) > per_file_cap else ""
        chunk = f"\n=== 产物 {rel} {note} ===\n{snippet}"
        if used + len(chunk) > total_cap:
            parts.append(f"\n=== 产物省略（超出预算）：{rel} ===")
            continue
        parts.append(chunk)
        used += len(chunk)
    return "\n".join(parts) if parts else "（无文本产物）"


def build_task_brief(scenario_dir: Path, task_key: str) -> str:
    result = json.loads((scenario_dir / f"{task_key}_result.json").read_text(encoding="utf-8"))
    lines = [f"## 任务原文\n{result.get('goal', '')}"]
    lines.append(f"\n## 执行状态\nstatus: {result.get('status')}，execution_success: {result.get('execution_success')}")
    results = result.get("results") or []
    if results:
        lines.append("\n## 子任务计划与结果")
        for item in results:
            task = item.get("task", {})
            lines.append(f"### [{item.get('status')}] {task.get('id')} {task.get('title')} "
                         f"(agent={item.get('agent')}, 依赖={task.get('depends_on')})")
            desc = (task.get("description") or "")[:800]
            lines.append(f"要求：{desc}")
            output = (item.get("output") or "")[:4000]
            err = item.get("error")
            if err:
                lines.append(f"错误：{err}")
            lines.append(f"输出：\n{output}")
    transcript = (result.get("transcript") or [])[result.get("task_transcript_start", 0):]
    if transcript:
        lines.append("\n## 群聊记录")
        for msg in transcript:
            sender = msg.get("sender", "?")
            content = str(msg.get("content", ""))[:2500]
            lines.append(f"- {sender}: {content}")
    lines.append("\n## 最终交付物（文件摘录）\n" + load_artifacts(scenario_dir, task_key))
    return "\n".join(lines)


def judge_task(llm, scenario_dir: Path, task_key: str) -> dict[str, Any]:
    brief = build_task_brief(scenario_dir, task_key)
    response = llm.generate([
        {"role": "system", "content": RUBRIC},
        {"role": "user", "content": brief[:900000]},
    ])
    from evoagentx.core.module_utils import parse_json_from_text
    data = parse_json_from_text(response.content)
    if not isinstance(data, dict):
        data = {"raw": response.content}
    return data


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--judge", action="store_true", help="同时运行 LLM 评审")
    args = parser.parse_args()
    load_dotenv(ROOT / ".env")

    run_dir: Path = args.run_dir
    overall = json.loads((run_dir / "overall_summary.json").read_text(encoding="utf-8"))
    md: list[str] = [f"# Mid_Test 运行汇总（{overall.get('started_at', '')}，模型 {overall.get('model')}）\n"]

    judge_out: dict[str, Any] = {}
    llm = get_llm({"llm_type": "HKGAILM", "timeout": 900, "max_retries": 2,
                   "temperature": 0, "max_tokens": 8192}) if args.judge else None

    for scenario_id, summary in overall["scenarios"].items():
        md.append(f"\n## {SCENARIO_TITLES.get(scenario_id, scenario_id)}（{scenario_id}）\n")
        md.append(f"角色：{'、'.join(summary['agents'])}\n")
        sdir = run_dir / scenario_id
        for task_key, info in summary["tasks"].items():
            md.append(f"\n### {task_key}：status=**{info['status']}**，execution_success={info['execution_success']}，"
                      f"耗时 {info['elapsed_seconds']}s，{info['num_subtasks']} 个子任务\n")
            md.append(f"> 任务：{info['goal'][:120]}...\n")
            if info.get("subtask_status"):
                md.append("\n| 子任务 | 状态 | Agent | 错误 |\n|---|---|---|---|")
                for sid, st in info["subtask_status"].items():
                    md.append(f"| {sid} | {st['status']} | {st.get('agent') or '-'} | {(st.get('error') or '')[:60]} |")
            files = info.get("artifact_files") or {}
            if files:
                md.append("\n工作区文件：" + "、".join(
                    f"{owner}/{name}" for owner, names in files.items() for name in names))
            if args.judge and llm is not None:
                print(f"评审 {scenario_id}/{task_key} ...", flush=True)
                verdict = judge_task(llm, sdir, task_key)
                judge_out[f"{scenario_id}/{task_key}"] = verdict
                if "overall" in verdict:
                    md.append(f"\nLLM 评审 overall：**{verdict['overall']}**"
                              f"（自评，同模型族，仅供参考）")

    (run_dir / "summary.md").write_text("\n".join(md), encoding="utf-8")
    if judge_out:
        (run_dir / "judge_results.json").write_text(
            json.dumps(judge_out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"汇总完成：{run_dir / 'summary.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
