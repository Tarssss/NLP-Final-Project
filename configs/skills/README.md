# 技能编写指南

技能是按角色注入给 Agent 的标准作业流程（SOP）。Agent 执行任务时，命中的技能文本
会作为系统指令注入其提示词，引导它按流水线工作。

## 如何新增一个技能

在 `configs/skills/` 下新建一个 `.md` 文件（`README.md` 除外），格式：

```markdown
---
name: my-skill-name
roles: [dev, qa]
capabilities: [testing]
description: 一句话说明这个技能管什么
priority: 3
---

1. 第一条纪律，写得具体、可执行。
2. 第二条纪律。可以引用实测教训作为理由。

最后说明交付物要求。
```

## 字段说明

| 字段 | 必填 | 说明 |
|---|---|---|
| `name` | 是 | 技能唯一标识（kebab-case），全库不能重复 |
| `roles` | 二选一 | 生效的 Agent 角色名列表；`["*"]` 表示所有角色 |
| `capabilities` | 二选一 | 按能力命中：与 Agent 声明的能力有交集即生效 |
| `description` | 建议 | 注入时显示在标题旁 |
| `priority` | 可选 | 数字越大越靠前；全局纪律类建议 10，角色流水线 2-3 |

`roles` 与 `capabilities` 至少声明一项，否则该技能永远不会被命中（加载时报错）。

## 命中规则

一个 Agent 会拿到所有满足以下任一条件的技能：
- 技能 `roles` 含 `*` 或该 Agent 的 `role`
- 技能 `capabilities` 与该 Agent 的 `capabilities` 有交集

## 写作建议

- **具体、可执行、带检查动作**："逐项加总权重核对是否为 100%" 优于 "注意数据准确性"。
- **引用实测教训作为理由**（用括号简述），Agent 遵循带原因的纪律的效果更好。
- 单个技能正文建议不超过 1600 字符（超长会被截断注入）。
- 全局纪律类技能（工具失败、步数预算）用 `roles: ["*"]` 并给高 priority。

## 消融开关

`main.py run` / `main.py benchmark` 支持 `--no-skills`，用于关闭技能注入做对照实验。
