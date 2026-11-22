from __future__ import annotations

import json
from graphlib import CycleError, TopologicalSorter
from typing import Any

from pydantic import Field

from ..core.module_utils import parse_json_from_text
from .agent import Agent


def validate_tasks(data: Any, max_tasks: int | None = None) -> list[dict[str, Any]]:
    """Normalize a plan without dropping dependencies or silently repairing cycles."""
    if isinstance(data, dict):
        data = data.get("tasks", [data])
    if not isinstance(data, list) or not data:
        raise ValueError("任务计划必须是非空 JSON 数组")
    if max_tasks is not None and len(data) > max_tasks:
        raise ValueError(f"任务计划超过限制 {max_tasks}；不能截断依赖图")
    tasks: list[dict[str, Any]] = []
    for index, item in enumerate(data, 1):
        if not isinstance(item, dict):
            raise ValueError(f"第 {index} 个任务必须是对象")
        task = dict(item)
        task_id = str(item.get("id") or f"task-{index}")
        description = str(item.get("description") or item.get("title") or "").strip()
        if not description:
            raise ValueError(f"任务 {task_id} 缺少描述")
        dependencies = item.get("depends_on", [])
        if not isinstance(dependencies, list) or not all(isinstance(d, str) for d in dependencies):
            raise ValueError(f"任务 {task_id} 的 depends_on 必须是字符串数组")
        acceptance = item.get("acceptance", [])
        if not isinstance(acceptance, list) or not all(isinstance(rule, (dict, str)) for rule in acceptance):
            raise ValueError(f"任务 {task_id} 的 acceptance 必须是验收规则数组")
        retries = item.get("max_retries")
        if retries is not None and (isinstance(retries, bool) or not isinstance(retries, int) or retries < 0 or retries > 5):
            raise ValueError(f"任务 {task_id} 的 max_retries 必须在 0 到 5 之间")
        if retries is None:
            task.pop("max_retries", None)
        task.update(id=task_id, title=str(item.get("title") or item.get("task") or task_id),
                    role=str(item.get("role") or "general"), description=description,
                    depends_on=list(dict.fromkeys(dependencies)))
        tasks.append(task)
    ids = [task["id"] for task in tasks]
    if len(set(ids)) != len(ids):
        raise ValueError("任务 id 不能重复")
    known = set(ids)
    for task in tasks:
        missing = set(task["depends_on"]) - known
        if missing:
            raise ValueError(f"任务 {task['id']} 引用了不存在的依赖: {sorted(missing)}")
    try:
        tuple(TopologicalSorter({task["id"]: task["depends_on"] for task in tasks}).static_order())
    except CycleError as exc:
        raise ValueError(f"任务依赖存在环，无法调度: {exc.args[1]}") from exc
    return tasks


class TaskPlanner(Agent):
    """Use the configured model to produce a validated dependency DAG."""

    role: str = "manager"
    capabilities: list[str] = Field(default_factory=lambda: ["planning", "decomposition"])
    worker_specs: list[dict[str, Any]] = Field(default_factory=list)
    max_tasks: int = Field(default=14, ge=1, le=100)

    def plan(self, goal: str, max_tasks: int | None = None) -> list[dict[str, Any]]:
        max_tasks = self.max_tasks if max_tasks is None else max_tasks
        if isinstance(max_tasks, bool) or not isinstance(max_tasks, int) or not 1 <= max_tasks <= 100:
            raise ValueError("max_tasks 必须为 1 到 100 的整数")
        if self.llm is None:
            raise ValueError("TaskPlanner 未配置 LLM")
        system = (
            "你是任务规划器。将目标拆成可执行的有向无环任务图，只输出 JSON 数组。"
            "每个元素包含 id（唯一字符串）、title、role（researcher/coder/reviewer/general）、"
            "description（具体操作和验收标准）、depends_on（前置任务 id 数组）。"
            "只有真正独立的任务才没有依赖；下游将显式收到前置任务的输出文本。"
            "每个 Agent 的文件目录独立，但所有 Agent 都有 shared_read 只读工具，"
            "审阅/核查/测试类任务的 description 中必须指示：用 shared_read 读取上游交付的文件正本，"
            "不得仅凭交接摘要下结论。"
            "可以加 capabilities（必需能力数组）和 max_retries（0 到 5）。"
            "不要编造用户尚未提供的事实；缺少必要信息时返回 "
            '{"clarification":"需要向用户确认的问题"}。'
            "交付纪律："
            "（1）同一交付物只指定唯一正本（明确到哪个角色产出哪个文件），禁止并行产出多版本；"
            "（2）测试/评审类任务发现的必改项，必须有显式的修复子任务和依赖它的复验子任务，"
            "未安排复验之前不得安排『最终交付/签发/打包发布』类任务；"
            "（3）修复任务的 description 必须引用缺陷编号或原审核条目，复验任务必须逐条对照。"
            "（4）最终验收评审不得与签发合并，也不得是最后一个子任务：其后必须跟随"
            "『终审缺陷修复』（依赖验收评审）、『独立复验』（依赖修复）与『条件签发』（依赖复验）；"
            "验收评审的 description 要求逐条编号输出必改项（含文档与实现一致性问题，无则写 0 条）；"
            "修复任务必须分派给**缺陷文件的所有者角色**（文件在谁的工作区就由谁修），"
            "逐条对照编号并同步修订全部相关文档，禁止以『不在写入范围』为由拒修——"
            "文件不在你工作区时用 shared_read 核对；有 canonical_revision 时提出修订，再显式安排"
            "原文件所有者 apply，只有应用到正本之后才能安排独立复验；没有该工具则把修复派回所有者。"
            "（4b）修订应用必须落成显式子任务：凡评审/测试任务可能产生 canonical_revision 提案，"
            "其后必须紧跟一个『所有者应用修订』子任务（依赖该评审任务，分派给被修文件的所有者角色），"
            "其 description 指示：先 canonical_revision list 清点全部提案，read 逐条审阅，"
            "凡必改级提案逐一 apply 到正本并记录前后哈希；apply 后才允许下游复验。"
            "『条件签发』任务的 description 必须包含机械清点步骤：canonical_revision list 确认"
            "无未应用提案、逐条核对验收评审编号项已应用到正本；存在未决必改项时签发状态只能是"
            "rejected 或 conditional 并列出清单，禁止 approved。"
            "复验与导入必须传入刚审核过的完整 expected_sha256，失配按工具给出的重读调用取当前正本并重审。"
            "条件签发必须如实区分 approved、conditional、rejected；残留必改项不得报告完全通过或已发布。"
            "（5）涉及 UI/网页交付的任务，description 中要求用 browser_check 做真实渲染验证并产出截图存证。"
            "（6）不同故事/主题不得共用同一正本文件：每个独立交付主题使用独立命名的正本文件，"
            "防止多主题互相覆盖。"
        )
        if max_tasks >= 4:
            system += (
                f"\n本次硬预算为 {max_tasks} 个子任务。复杂交付至少为终轮验收评审、所有者修复、"
                "独立复验、条件签发预留 4 个节点，并使其依次依赖。优先合并早期研究或文档任务，"
                "不能把预算全花在初稿与重复审阅后再省略终轮修复；多所有者修复需要额外节点时从前期预算中预留。"
                "复合目标覆盖纪律：只要目标包含两类以上交付（如『方案+说明』『研究+实现+测试』"
                "『正文+多渠道文案』），计划必须为每个交付阶段分别安排子任务，并让研究、生产、"
                "评审、面向用户交付的承担角色各司其职；只有目标本身确实是单一动作时才允许极简计划，"
                "且必须在该子任务 description 中写明『目标为单一动作』的判定理由。"
            )
        else:
            system += (
                f"\n本次硬预算仅 {max_tasks} 个子任务，不能容纳完整四阶段终审链。"
                "若目标必须经过该链才能完成，请请求增加预算或缩小范围；不得虚构已复验和已签发。"
            )
        if self.worker_specs:
            system += (
                "\n实际可用 Worker 如下。只能使用其中已有的 role/capabilities；"
                "capabilities 必须从对应 Worker 已声明的能力中逐字选取（拿不准就省略，"
                "角色匹配即可分派），不得发明新能力词；"
                "不要为不可用角色安排任务，缺少必要能力时请求用户澄清：\n"
                + json.dumps(self.worker_specs, ensure_ascii=False)
            )
        # 有界重试：LLM 偶发输出无法解析（实测 88s 失败一次），明确告知上次输出无效后
        # 重试一次；两次都失败则按原样抛错，不做静默修复。
        last_error: ValueError | None = None
        for attempt in range(2):
            user = f"目标：{goal}\n最多 {max_tasks} 个子任务。"
            if last_error is not None:
                user += f"\n注意：上一次输出无效（{last_error}），请严格只输出合法 JSON 数组。"
            response = self.llm.generate([
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ])
            data = parse_json_from_text(response.content)
            if isinstance(data, dict) and data.get("clarification"):
                raise ClarificationRequired(str(data["clarification"]))
            try:
                tasks = validate_tasks(data, max_tasks=max_tasks)
                if (len(self.worker_specs) >= 3 and len(tasks) == 1
                        and "目标为单一动作" not in tasks[0]["description"]):
                    raise ValueError(
                        "多角色团队（%d 个 Worker）只规划了 1 个子任务：复合目标必须为研究/生产/"
                        "评审/面向用户交付等阶段分别安排子任务；单一动作须在 description 中说明"
                        "『目标为单一动作』的判定理由" % len(self.worker_specs)
                    )
            except ValueError as exc:
                last_error = exc
                continue
            if self.worker_specs:
                for task in tasks:
                    role = task["role"].lower()
                    if not any(role in {"general", "any", str(spec.get("role", "general")).lower(),
                                        *(str(c).lower() for c in spec.get("capabilities", []))}
                               for spec in self.worker_specs):
                        raise ValueError(f"任务 {task['id']} 请求了不可用角色: {task['role']}")
            return tasks
        if last_error is not None:
            raise last_error
        raise ValueError("任务计划生成失败：未获得有效计划")


class ClarificationRequired(ValueError):
    """Planning needs a human answer; the manager may route it through HITL."""
