# 系统架构

```text
CLI -> Config -> TaskPlanner -> validated DAG
                              |
                 AgentManager / TopologicalSorter
                 ThreadPoolExecutor / retry / reassign
                   |             |             |
                researcher    executor      reviewer
                 memory        memory        memory
                 workspace     workspace     workspace
                   +--------- explicit outputs --------+
                              |
            ActionAgent -> allowlisted Tools -> HITL gate
                              |
               Evaluator -> verified reflection -> JSONL
                              |
         Benchmark -> external case acceptance -> completion rate
```

任务字段为 `id/title/role/description/depends_on`，可选 `capabilities/max_retries/acceptance`。依赖图使用标准库 `graphlib` 校验，独立任务使用线程池执行。同一 Worker 同时只运行一个任务，避免工具事件和个人记忆互相覆盖。失败优先换可用的匹配 Worker，重试次数有上限；耗尽后阻断依赖任务。

每次尝试保留输出、耗时、错误、评测、工具调用和工作目录；任务结果保留显式依赖输入。模型 HTTP 请求、Python 执行和工具循环都有界限。线程池不能强行终止任意自定义 Python Agent，因此扩展 Agent 也必须遵守超时契约。

`execution_success` 表示运行期全部任务完成，`success=None` 表示缺少独立验收，`success=True` 表示任务级检查通过。课程完成率另由 Benchmark 的外部 `case.acceptance` 计算，不能把规划器自己提出的简单规则当成课程标准。

## 模块落点

| 模块 | 文件 | 实现 |
|---|---|---|
| 规划调度 | `agents/task_planner.py`, `agent_manager.py` | DAG、并行、重试、能力匹配、澄清 |
| 执行 | `agents/agent.py`, `action_agent.py` | 个人记忆、工具白名单、有界循环 |
| 工具 | `tools/` | 文件、Python、Wikipedia/Brave、Git |
| 通信审批 | `communication/`, `hitl/` | 线程安全消息、会话隔离、JSONL、审批审计 |
| 记忆 RAG | `memory/`, `rag/` | TF-IDF、字符分块、版本化反思 |
| 持久化 | `storages/` | JSONL、JSON 索引、SQLite WAL/迁移 |
| 验收 | `evaluators/`, `benchmark/` | 结构化规则、外部数据集、失败归因 |
| 代码动作 | `actions/` | 复用 Planner、代码抽取、可信测试、文本动作 |

## 设计边界

1. 本项目沿用所给骨架，并复用 graphlib、线程池、SQLite、scikit-learn、Pydantic、httpx；不重新实现拓扑算法和向量运算。
2. 保留原来的 `vectore_stores` 目录拼写以兼容导入。
3. 本地工作目录是逻辑隔离；文件工具有路径检查，Python 本地运行不是强隔离。Docker 仅是可选执行后端，尚未在本环境实测。
4. 无 UI，不实现原架构明确排除的 Debate。密钥、课程闭集、团队身份及历史贡献不由代码伪造。
5. 反思是依据检查结果生成的可追溯经验，不宣称已经测得自我进化收益。
