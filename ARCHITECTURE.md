# 系统架构与未完成清单

## 1. 总体架构

```text
                 ┌────────────── 入口 (main.py / CLI / 未来 Gradio) ─────────────┐
                 │                                                              │
  Human ────────▶│ Config → AgentManager → MessageBus / ChatSession             │
                 │                       → Hitl (ApprovalManager)               │
                 └───────────────────────────────┬──────────────────────────────┘
                                                 │
                          ┌──────────────────────▼───────────────────────┐
                          │  Manager / TaskPlanner：任务分解、协商、委派      │
                          └──────────────────────┬───────────────────────┘
                 ┌────────────────────────────────┼────────────────────────────┐
                 │                                │                             │
           ┌─────▼─────┐                    ┌─────▼─────┐                 ┌─────▼─────┐
           │ Agent A    │                    │ Agent B    │                 │ Agent C    │
           │ workspace A│                    │ workspace B│                 │ workspace C│
           │ memory A   │                    │ memory B   │                 │ memory C   │
           └─────┬─────┘                    └─────┬─────┘                 └─────┬─────┘
                 └────────────── Tools (file / python / search / git) ───────────┘
                                                 │
                          ┌──────────────────────▼───────────────────────┐
                          │ Models: DeepSeek / HKGAI / Mock              │
                          └──────────────────────┬───────────────────────┘
                          ┌──────────────────────▼───────────────────────┐
                          │ Optimizers (SEW 等)：进化 workflow             │
                          └──────────────────────┬───────────────────────┘
                          ┌──────────────────────▼───────────────────────┐
                          │ Benchmark + Evaluator：完成率 / 执行时间       │
                          └──────────────────────────────────────────────┘
```

数据流：用户高层任务 → Config 构建 Agent 集合 → Manager/TaskPlanner 拆解并委派 →
MessageBus 记录群聊/私聊 → Worker 在各自 workspace 内通过 Tools 执行（关键动作触发
HITL）→ 经验写入个人 LongTermMemory → 结果回传汇总 → EvaluationRunner 记录
Task Completion Rate 与 Execution Time → EvolutionPipeline 消费评估结果优化 workflow。

## 2. 模块与建议分工

| 模块 | 路径 | 建议负责人 | 当前状态 |
|---|---|---|---|
| 编排 / Agent | `agents/`, `communication/` | A | 任务分解 + 能力委派 + 群聊/私聊骨架已接线；协商/辩论未实现 |
| 沙箱 / 工具 | `utils/workspace.py`, `tools/` | B | 本地 workspace + 文件/Python 工具可用；Docker/搜索/Git 未做 |
| 记忆 / 进化 / 模型 | `memory/`, `models/`, `optimizers/` | C | 每 Agent 记忆 + HKGAI 已接线；反思/SEW 未做 |
| 评测 / 交付 | `benchmark/`, `evaluators/`, `hitl/` | D | 指标/runner 框架/HITL 审批门已接线；Evaluator/数据集未做 |

## 3. 已完成（可运行）

- `core/message.py`：统一 Message 契约（role/content/sender/channel/id/time）。
- `communication/bus.py` + `conversation.py`：群聊、1-on-1 私聊与人机消息总线。
- `models/mock_model.py`：确定性 Mock，离线可跑。
- `models/hkgai_model.py`：接入真实 HKGAI（OpenAI 兼容）网关。
- `config.py`：`Config.from_file` 读取 `configs/default.yaml` 并构建 Agent。
- `agents/agent.py`：Agent 持有 LLM、tools、workspace、bus、HITL 与个人长期记忆。
- `agents/task_planner.py`：用 LLM 输出 JSON 子任务（role/title/description）。
- `agents/agent_manager.py`：任务分解 → 能力匹配 → 委派 → 群聊记录 → 汇总。
- `agents/action_agent.py`：LLM 选工具 → 执行 → 观察 → 再决策的 ReAct 循环。
- `tools/file_tool.py`、`tools/interpreter_python.py`：文件读写与 Python 执行。
- `utils/workspace.py`：按 Agent 隔离的本地工作目录，带越界校验。
- `memory/long_term_memory.py`：JSONL 长期记忆写入与关键词检索。
- `storages/db_stores/sqlite.py`：轻量 SQLite 存储。
- `hitl/hitl.py`：控制台人在回路。
- `benchmark/measures.py`、`benchmark/runner.py`：指标与评测流水线骨架。
- `optimizers/pipeline.py`：评估结果 → workflow 进化的接线点。
- `main.py demo` 与 `tests/test_smoke.py`：可离线自检。

## 4. 未完成清单（对应代码内 TODO(UNFINISHED)）

### 高优先级（决定最终评测成绩）

- [x] `models/hkgai_model.py`：OpenAI 兼容网关调用（key 放 `.env`）。
- [x] `agents/task_planner.py` + `agents/agent_manager.py`：LLM 分解 + 能力委派 + 群聊记录。
- [x] `communication/`：1-on-1 私聊、群聊、HITL 消息记录。
- [x] `agents/action_agent.py`：工具调用循环与关键动作 HITL 门。
- [ ] `models/deepseek_model.py`：真实 API、重试、超时、限流、token 统计、tools 参数。
- [ ] `agents/task_planner.py`：任务依赖 DAG、并行调度与失败重试。
- [ ] `agents/agent_manager.py`：角色协商、冲突消解、死锁检测、Agent-to-Agent 动态再委派策略。
- [ ] `utils/workspace.py` → Docker 沙箱：每 Agent 一个容器、强隔离、防数据泄漏。
- [ ] `tools/search_base.py`、`tools/git_tool.py`：搜索与 Git（push 强制 HITL）。
- [ ] `benchmark/course_dataset.py`、`evaluators/evaluator.py`：加载闭集 Test Set、判定完成与失败归因。
- [ ] `hitl/approval_manager.py`：细粒度风险分级与持久化审批记录。

### 中优先级（记忆进化闭环）

- [ ] `memory/context_manager.py` + 向量检索：嵌入 + 相似度，先不引入重型向量库。
- [ ] `memory/memory_manager.py`：把反思结果写回并做版本化。
- [ ] `actions/code_extraction.py`、`actions/code_verification.py`：生成代码 → 测试验证。
- [ ] `optimizers/optimizer.py`（SEW）：候选 workflow 生成、评估、选择、变异、迭代。
- [ ] `benchmark/measures.py` 周边：memory on/off、多/单 Agent 消融对比。

### 低优先级（利于演示，不计评分）

- [ ] `frameworks/multi_agent_debate/`：辩论式协作。
- [ ] `rag/`：文档切分、嵌入、索引、检索、后处理。
- [ ] `tools/interpreter_python.py`：CPU/内存/网络限制。
- [ ] Gradio/Streamlit 界面（课程明确不奖励前端，保持极简即可）。

## 5. 关键约束提醒

1. 只用 DeepSeek 或 HKGAI，禁止 OpenAI/Anthropic API。
2. 每个 Agent 独立 workspace 与独立 memory，跨 Agent 共享只能走显式 artifact 接口。
3. 关键操作（尤其 git push、文件删除）必须先 HITL 审批。
4. 只处理 Markdown / Plain Text，不做 PDF/Word/PPT 解析。
5. 完成率必须由验收条件/测试用例判定，不能依赖 Agent 自报成功。
6. Git 提交记录要持续、每人都有实质代码贡献，避免最后一次性提交。

