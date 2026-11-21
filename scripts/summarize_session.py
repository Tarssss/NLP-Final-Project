"""Summarize completed local Mid_Test runs from their recorded evidence."""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

from run_mid_test import SCENARIO_DIRS, parse_roles, parse_task


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def summarize(project: Path, directory: Path):
    cases = []
    scenario_exchanges = {}
    for scenario, folder in SCENARIO_DIRS.items():
        matches = list(directory.glob(f"*/{scenario}/scenario_summary.json"))
        if len(matches) != 1:
            raise ValueError(f"{scenario}: expected exactly one completed scenario")
        run = matches[0].parent
        summary = read_json(matches[0])
        metadata = read_json(run.parent / "overall_summary.json")
        if metadata["model"] != "Codex-session-mediated":
            raise ValueError(f"{scenario}: unexpected backend {metadata['model']}")
        mailbox = run / "mailbox"
        requests = {p.name.split(".")[0] for p in mailbox.glob("*.request.json")}
        responses = {p.name.split(".")[0] for p in mailbox.glob("*.response.json")}
        if not requests or responses != requests:
            raise ValueError(f"{scenario}: incomplete mailbox exchange")
        scenario_exchanges[scenario] = len(requests)
        previous_id = None
        for key, task_file in [("task_1", "02_task_1.md"), ("task_2", "03_task_2.md")]:
            result = read_json(run / f"{key}_result.json")
            expected_goal = parse_task(project / "Mid_Test" / folder / task_file)
            if result["goal"] != expected_goal:
                raise ValueError(f"{scenario}/{key}: task text differs from supplied prompt")
            log = result.get("transcript", [])
            channels = {m["channel"] for m in log if m["channel"].startswith("group:")}
            if len(channels) != 1 or (previous_id is not None and previous_id not in channels):
                raise ValueError(f"{scenario}/{key}: missing shared scenario session")
            previous_id = next(iter(channels))
            tasks = result.get("results", [])
            tool_events = [evt for sub in tasks for att in sub.get("attempts", []) for evt in att.get("tool_events", [])]
            archive = run / "artifacts" / key
            outcomes = {agent["id"] for agent in parse_roles(project/"Mid_Test"/folder/"01_role_initialization.md")}
            actual = {sub.get("agent") for sub in tasks}
            imports = []
            for event in tool_events:
                if event["tool"] == "file_import":
                    observation = event["result"]
                    payload = observation.get("result") or {}
                    imports.append({"arguments": event.get("args"), "success": observation["success"],
                                    "sha256": payload.get("sha256") if isinstance(payload, dict) else None})
            cases.append({
                "scenario": scenario, "task": key, "goal": expected_goal,
                "session": previous_id, "status": result["status"],
                "execution_success": result["execution_success"],
                "planner_criteria_success": result.get("success"),
                "roles": sorted(actual), "all_four_roles_participated": actual == outcomes,
                "file_import_receipts": imports,
                "subtasks": len(tasks), "tools": dict(Counter(e["tool"] for e in tool_events)),
                "unsuccessful_tool_observations": sum(not e.get("result", {}).get("success", False) for e in tool_events),
                "elapsed_seconds": summary["tasks"][key]["elapsed_seconds"],
                "artifacts": sorted(p.relative_to(archive).as_posix() for p in archive.rglob("*") if p.is_file()),
                "record": (run / f"{key}_result.json").relative_to(project).as_posix(),
            })
    return {"experiment": "operator-mediated Codex session", "hkgai_calls": 0,
            "scenario_mailbox_pairs": scenario_exchanges, "task_count": len(cases), "tasks": cases}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    root = Path(__file__).resolve().parents[1]
    parser.add_argument("--directory", type=Path, default=root / "results/v14-session")
    parser.add_argument("--output", type=Path, default=root / "results/v14/session_summary.json")
    args = parser.parse_args()
    summary = summarize(root, args.directory.resolve())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{len(summary['tasks'])} tasks; summary: {args.output}")

