"""流水化技能库：按角色注入 SOP 文本，帮助 Agent 遵循标准作业流程。

技能是 Markdown 文件（YAML frontmatter + 正文），存放于 configs/skills/。
组员新增技能只需新增一个 .md 文件，不需要改代码。
"""
from __future__ import annotations

from pathlib import Path

import yaml
from pydantic import Field

from ..core.base_config import BaseConfig


class Skill(BaseConfig):
    """单个技能：frontmatter 元数据 + SOP 正文。"""

    name: str
    roles: list[str] = Field(default_factory=list)
    capabilities: list[str] = Field(default_factory=list)
    description: str = ""
    priority: int = 0
    body: str = ""


class SkillLibrary(BaseConfig):
    """从目录加载技能，并按角色/能力匹配、渲染为带预算的注入文本。"""

    directory: str = ""
    skills: list[Skill] = Field(default_factory=list)
    per_skill_chars: int = Field(default=1600, gt=0)
    max_chars: int = Field(default=12000, gt=0)

    @classmethod
    def from_directory(cls, path: str | Path) -> "SkillLibrary":
        source = Path(path)
        if not source.is_dir():
            raise ValueError(f"技能目录不存在: {source}")
        skills: list[Skill] = []
        problems: list[str] = []
        seen: set[str] = set()
        for file in sorted(source.glob("*.md")):
            if file.name == "README.md":
                continue  # 编写指南不是技能
            try:
                skill = _parse_skill_file(file.read_text(encoding="utf-8"))
            except ValueError as exc:
                problems.append(f"{file.name}: {exc}")
                continue
            if skill.name in seen:
                problems.append(f"{file.name}: 技能名重复 {skill.name}")
                continue
            seen.add(skill.name)
            skills.append(skill)
        if problems:
            raise ValueError("技能文件存在问题:\n" + "\n".join(problems))
        return cls(directory=str(source), skills=skills)

    def for_agent(self, role: str, capabilities: list[str]) -> list[Skill]:
        """技能命中：roles 含 "*" 或 agent 的 role，或 capabilities 与 agent 能力有交集。"""
        role_key = role.lower()
        cap_keys = {c.lower() for c in capabilities}
        matched = [skill for skill in self.skills
                   if "*" in skill.roles or role_key in {r.lower() for r in skill.roles}
                   or cap_keys & {c.lower() for c in skill.capabilities}]
        return sorted(matched, key=lambda s: (-s.priority, s.name))

    def render_for(self, role: str, capabilities: list[str]) -> str:
        """渲染该 agent 的 SOP 注入文本；无命中技能返回空串。"""
        matched = self.for_agent(role, capabilities)
        if not matched:
            return ""
        sections: list[str] = []
        used = 0
        for skill in matched:
            header = f"### {skill.name}" + (f"（{skill.description}）" if skill.description else "")
            body = skill.body.strip()[:self.per_skill_chars]
            note = "（截断）" if len(skill.body.strip()) > self.per_skill_chars else ""
            section = f"{header}{note}\n{body}"
            available = self.max_chars - used - (1 if sections else 0)
            if available <= 0:
                break
            sections.append(section[:available])
            used += len(sections[-1]) + (1 if len(sections) > 1 else 0)
        return "\n\n".join(sections)


def _parse_skill_file(text: str) -> Skill:
    """解析 frontmatter + 正文；字段缺失或格式错误直接报错，不静默修复。"""
    parts = text.split("---", 2)
    if len(parts) != 3 or parts[0].strip():
        raise ValueError("必须以 '---' 包裹的 YAML frontmatter 开头")
    try:
        meta = yaml.safe_load(parts[1]) or {}
    except yaml.YAMLError as exc:
        raise ValueError(f"frontmatter YAML 无法解析: {exc}") from exc
    if not isinstance(meta, dict):
        raise ValueError("frontmatter 必须是键值映射")
    if not str(meta.get("name", "")).strip():
        raise ValueError("frontmatter 缺少必填字段: name")
    roles = meta.get("roles", [])
    capabilities = meta.get("capabilities", [])
    for key, value in (("roles", roles), ("capabilities", capabilities)):
        if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
            raise ValueError(f"{key} 必须是字符串数组")
    if not roles and not capabilities:
        raise ValueError("roles 与 capabilities 至少声明一项，否则技能永远不会被命中")
    body = parts[2].strip()
    if not body:
        raise ValueError("技能正文为空")
    return Skill(
        name=str(meta["name"]).strip(),
        roles=[str(item) for item in roles],
        capabilities=[str(item) for item in capabilities],
        description=str(meta.get("description", "")).strip(),
        priority=int(meta.get("priority", 0)),
        body=body,
    )
