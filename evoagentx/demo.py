"""A deterministic integration fixture, explicitly NOT an LLM benchmark."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .agents.task_planner import TaskPlanner
from .config import Config
from .evaluators.evaluator import Evaluator
from .models.base_model import BaseLLM, LLMResponse


DEMO_PLAN = [
    {"id": "collect", "title": "Prepare source values", "role": "researcher", "description": "[collect] Prepare values 2, 4, 6.",
     "acceptance": [{"type": "json_equals", "value": {"values": [2, 4, 6]}}]},
    {"id": "criteria", "title": "Prepare validation criteria", "role": "reviewer", "description": "[criteria] Prepare expected count 3 and sum 12.",
     "acceptance": [{"type": "json_equals", "value": {"count": 3, "sum": 12}}]},
    {"id": "compute", "title": "Compute from shared source", "role": "coder", "depends_on": ["collect", "criteria"],
     "description": "[compute] Use explicitly shared values, write summary.json and return it.",
     "acceptance": [{"type": "file_json_equals", "path": "summary.json", "value": {"count": 3, "sum": 12, "mean": 4.0}}]},
    {"id": "review", "title": "Verify summary", "role": "reviewer", "depends_on": ["compute", "criteria"],
     "description": "[review] Compare shared summary with criteria; write review.json.",
     "acceptance": [{"type": "file_json_equals", "path": "review.json", "value": {"verified": True}}]},
]


class DemoLLM(BaseLLM):
    """Scripted decisions around real tool results, used only by `demo`."""
    name = "ScriptedDemoLLM"

    def generate(self, messages: list[dict[str, Any]], tools=None) -> LLMResponse:
        if tools is None:
            return LLMResponse(content=json.dumps(DEMO_PLAN))
        observations = [m for m in messages if m["role"] == "tool"]
        if observations:
            observation = json.loads(observations[-1]["content"])
            if not observation["success"]:
                raise RuntimeError(f"Demo tool failed: {observation}")
            return LLMResponse(content=observation["result"]["output"].strip())
        task = next(m["content"] for m in messages if m["role"] == "user")
        if task.startswith("[collect]"):
            code = "import json; print(json.dumps({'values': [2, 4, 6]}))"
        elif task.startswith("[criteria]"):
            code = "import json; print(json.dumps({'count': 3, 'sum': 12}))"
        else:
            # Dependency outputs are explicit data, not reads of another worker's directory.
            inputs = json.loads(task.split("显式共享的前置任务输出（按任务 id）：\n", 1)[1])
            if task.startswith("[compute]"):
                values = json.loads(inputs["collect"]["output"])["values"]
                code = ("import json\nfrom pathlib import Path\n" + f"values = {values!r}\n" +
                        "result = {'count':len(values),'sum':sum(values),'mean':sum(values)/len(values)}\n"
                        "Path('summary.json').write_text(json.dumps(result), encoding='utf-8')\nprint(json.dumps(result))")
            else:
                summary = json.loads(inputs["compute"]["output"])
                criteria = json.loads(inputs["criteria"]["output"])
                code = ("import json\nfrom pathlib import Path\n" + f"summary={summary!r}\ncriteria={criteria!r}\n" +
                        "assert all(summary[k] == v for k,v in criteria.items())\n"
                        "result={'verified':True}\nPath('review.json').write_text(json.dumps(result), encoding='utf-8')\n"
                        "print(json.dumps(result))")
        return LLMResponse(tool_calls=[{"id": "demo-python", "type": "function", "function": {
            "name": "python_interpreter", "arguments": json.dumps({"code": code})}}])


def run_demo(output_dir: Path) -> dict[str, Any]:
    output_dir.mkdir(parents=True, exist_ok=False)
    cfg = Config(llm_config={"llm_type": "MockLLM"}, runtime_dir=str(output_dir / "runtime"), agents=[
        {"name": "collector", "role": "researcher", "tools": ["python_interpreter"]},
        {"name": "calculator", "role": "coder", "tools": ["python_interpreter"]},
        {"name": "reviewer", "role": "reviewer", "tools": ["python_interpreter"]},
    ])
    manager = cfg.build_manager()
    manager.bus.storage_path = output_dir / "messages.jsonl"
    for agent in manager.agents:
        agent.llm = DemoLLM()
    result = manager.run_goal("Offline data-processing integration fixture", TaskPlanner(name="planner", llm=DemoLLM()))
    # Top-level acceptance is external to the fixture's planning decisions.
    for item in result["results"]:
        item["workspace"] = str(manager.get(item["agent"]).workspace.root.resolve()) if item["agent"] else None
    acceptance = [{"task_id": "compute", "type": "file_json_equals", "path": "summary.json",
                   "value": {"count": 3, "sum": 12, "mean": 4.0}},
                  {"task_id": "review", "type": "file_json_equals", "path": "review.json", "value": {"verified": True}}]
    score = Evaluator().evaluate({"case": {"acceptance": acceptance}, "result": result})
    result.update(mode="scripted_offline_integration", formal_llm_benchmark=False,
                  score=score, tool_events={a.name: a.tool_events for a in manager.agents})
    (output_dir / "demo_result.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return result
