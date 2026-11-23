"""签发工具：机械核对交付物清单后出具签发记录。

通用不变量（不依赖任何具体任务/领域）：任何签发记录必须声明对象清单并逐项核对
存在性与 SHA-256；对象失配或缺失时禁止 approved。签发对象清单来自任务描述中的
交付物清单（由规划者在派发签发任务时写入 description）——工具强制把核对表写进
签发记录，使"签错对象/漏核对象"在结构上不可能被签成 approved。
"""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from pydantic import Field

from .file_tool import sha256_of
from .tool import Tool
from ..utils.workspace import AgentWorkspace

STATUSES = ("approved", "conditional", "rejected")


class SignoffTool(Tool):
    """对任务交付物清单逐项做存在性 + 哈希核对，出具含核对表的签发记录。"""

    name: str = "signoff"
    description: str = (
        "对任务交付物清单出具签发记录。deliverables 必须逐项给出 owner/path（可附 "
        "expected_sha256，来自任务描述的交付物清单或 shared_read 实测）；工具逐项核对"
        "存在性与哈希并把核对表写进签发记录。任何对象缺失/失配时禁止 approved。"
        "记录写入你自己的工作目录。"
    )
    inputs: dict[str, dict[str, Any]] = {
        "deliverables": {
            "type": "array",
            "description": ("本任务交付物清单（来自任务描述）。每项 {owner, path, expected_sha256?, "
                            "local_path?}；local_path 为打包副本在你工作目录内的路径（打包终检时提供，"
                            "用于核对包内副本与所有者正本当前版一致）"),
            "items": {
                "type": "object",
                "properties": {
                    "owner": {"type": "string", "description": "文件所有者（工作区名）"},
                    "path": {"type": "string", "description": "相对该所有者工作目录的路径"},
                    "expected_sha256": {"type": "string", "description": "期望哈希（64 位十六进制，可选）"},
                    "local_path": {"type": "string", "description": "打包副本在你工作目录内的路径（可选）"},
                },
                "required": ["owner", "path"],
            },
        },
        "status": {"type": "string", "enum": list(STATUSES),
                   "description": "签发状态：approved/conditional/rejected"},
        "findings": {"type": "string", "description": "签发发现与残留事项说明"},
        "record_path": {"type": "string", "description": "签发记录保存路径（相对你的工作目录）"},
    }
    required: list[str] | None = ["deliverables", "status", "findings"]

    agent_name: str = ""
    workspace: Path = Path("workspaces/default")
    workspaces_root: Path = Path("workspaces")

    def run(self, **kwargs: Any) -> Any:
        raw = kwargs.get("deliverables")
        status = str(kwargs.get("status", ""))
        findings = str(kwargs.get("findings", ""))
        record_rel = str(kwargs.get("record_path") or "signoff_record.md")
        if status not in STATUSES:
            raise ValueError(f"status 必须是 {STATUSES} 之一")
        if not isinstance(raw, list) or not raw:
            raise ValueError("deliverables 必须是非空数组：签发必须声明对象清单，"
                             "空清单不构成有效签发")
        checks, mismatches = [], []
        seen = set()
        for index, item in enumerate(raw, 1):
            if not isinstance(item, dict):
                raise ValueError(f"deliverables[{index}] 必须是对象")
            owner = str(item.get("owner", "")).strip()
            rel = str(item.get("path", "")).strip()
            expected = str(item.get("expected_sha256", "")).strip().lower() or None
            local_rel = str(item.get("local_path", "")).strip()
            if not owner or not rel:
                raise ValueError(f"deliverables[{index}] 缺少 owner 或 path")
            key = (owner, rel)
            if key in seen:
                raise ValueError(f"deliverables 存在重复对象: {owner}/{rel}")
            seen.add(key)
            src_root = self.workspaces_root / owner
            if not src_root.is_dir():
                raise ValueError(f"对象 {index} 的工作区不存在: {owner}")
            target = AgentWorkspace(root=src_root).resolve(rel)
            if not target.is_file():
                mismatches.append({"owner": owner, "path": rel, "problem": "文件不存在"})
                checks.append({"owner": owner, "path": rel, "exists": False,
                               "sha256": "", "expected": expected or "", "match": None,
                               "local_path": local_rel, "local_sha256": "", "local_match": None})
                continue
            actual = sha256_of(target)
            matched = (actual == expected) if expected else None
            if expected and not matched:
                mismatches.append({"owner": owner, "path": rel, "problem": "哈希失配",
                                   "expected": expected, "actual": actual})
            check = {"owner": owner, "path": rel, "exists": True,
                     "sha256": actual, "expected": expected or "", "match": matched,
                     "local_path": local_rel, "local_sha256": "", "local_match": None}
            # 打包终检：核对包内副本与所有者正本当前版一致（导入后正本可能又更新）。
            if local_rel:
                local_target = AgentWorkspace(root=self.workspace).resolve(local_rel)
                if not local_target.is_file():
                    mismatches.append({"owner": owner, "path": rel,
                                       "problem": f"包内副本不存在: {local_rel}"})
                else:
                    local_hash = sha256_of(local_target)
                    check["local_sha256"] = local_hash
                    if local_hash != actual:
                        mismatches.append({"owner": owner, "path": rel,
                                           "problem": ("包内副本与所有者正本当前版不一致"
                                                       "（正本可能已在导入后更新），请重新导入"),
                                           "local_sha256": local_hash, "canonical_sha256": actual})
                    check["local_match"] = (local_hash == actual)
            checks.append(check)
        if status == "approved" and mismatches:
            raise ValueError(
                f"存在 {len(mismatches)} 项失配/缺失对象，禁止 approved："
                + json_dumps_short(mismatches)
                + "。请先修复对象或将 status 改为 conditional/rejected 并如实列出。")
        record = self._render(checks, status, findings, mismatches)
        dest = AgentWorkspace(root=self.workspace).resolve(record_rel)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(record, encoding="utf-8")
        return {"status": status, "record_path": str(dest), "checks": checks,
                "mismatches": mismatches, "note": "对象核对表已写入签发记录"}

    def _render(self, checks: list[dict[str, Any]], status: str,
                findings: str, mismatches: list[dict[str, Any]]) -> str:
        stamp = datetime.now(timezone.utc).isoformat()
        has_local = any(check.get("local_path") for check in checks)
        lines = [
            "# 签发记录（机械核对）",
            "",
            f"- **签发者**：{self.agent_name}",
            f"- **时间**：{stamp}",
            f"- **状态**：{status}",
            "",
            "## 对象核对表（本任务交付物清单，逐项核对）",
            "",
            "| # | 所有者 | 路径 | 存在 | SHA-256（实际/期望前 12 位） | 一致 |"
            + (" 包内副本 | 副本一致 |" if has_local else ""),
            "|---|---|---|---|---|---|" + ("---|---|" if has_local else ""),
        ]
        for index, check in enumerate(checks, 1):
            expected = check["expected"] or "未声明"
            mark = "—" if check["match"] is None else ("✓" if check["match"] else "✗")
            row = (f"| {index} | {check['owner']} | {check['path']} | "
                   f"{'✓' if check['exists'] else '✗'} | "
                   f"{check['sha256'][:12] or '—'} / {str(expected)[:12]} | {mark} |")
            if has_local:
                if check.get("local_path"):
                    lmark = "—" if check.get("local_match") is None else (
                        "✓" if check["local_match"] else "✗")
                    row += f" {check['local_path']} | {lmark} |"
                else:
                    row += " — | — |"
            lines.append(row)
        if mismatches:
            lines += ["", "## 失配/缺失对象", ""]
            for item in mismatches:
                lines.append(f"- {item.get('owner')}/{item.get('path')}: {item.get('problem')}")
        lines += ["", "## 签发发现", "", findings.strip() or "（无补充发现）", "",
                  "说明：对象核对表由 signoff 工具机械生成；清单外的文件不属于本次签发范围。"]
        return "\n".join(lines) + "\n"


def json_dumps_short(mismatches: list[dict[str, Any]]) -> str:
    import json
    return json.dumps(mismatches, ensure_ascii=False)
