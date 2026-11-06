# NLP Final Project

基于 EvoAgentX 分层思路的多 Agent 协作框架。系统由 Manager 把高层任务拆成子任务，
再按角色和能力分配给专门 Agent。**不采用多 Agent Debate。**

每个 Agent 的差异由以下内容决定：

- `role` 和能力标签
- 专用 `system_prompt`
- 独立长期记忆
- 独立 workspace
- 独立的工具白名单

HKGAI 作为统一模型后端，它本身就是 DeepSeek 兼容模型。未实现的部分在代码中
标记为 `TODO(UNFINISHED)`。

## 文件职责

| 文件/目录 | 负责内容 |
|---|---|
| `configs/default.yaml` | 模型、Agent、角色、能力和工具白名单配置 |
| `evoagentx/config.py` | 读取配置、构建 Agent、注入 workspace/memory/tools |
| `evoagentx/models/` | HKGAI（DeepSeek 兼容）和 Mock 模型接口 |
| `evoagentx/agents/task_planner.py` | 调用 LLM 把目标拆成 JSON 子任务 |
| `evoagentx/agents/agent_manager.py` | 按 `role` / `capabilities` 把子任务分给专门 Agent |
| `evoagentx/agents/agent.py` | Agent 的模型调用和个人长期记忆读写 |
| `evoagentx/agents/action_agent.py` | 使用该 Agent 被允许的工具，并执行 HITL 检查 |
| `evoagentx/communication/` | 任务分派、结果回传、群聊和私聊消息 |
| `evoagentx/tools/file_tool.py` | 文件读取、写入、追加、更新、删除 |
| `evoagentx/tools/interpreter_python.py` | 在 Agent workspace 内执行 Python |
| `evoagentx/tools/search_base.py` | 互联网搜索工具 |
| `evoagentx/tools/git_tool.py` | Git commit/push 工具 |
| `evoagentx/memory/` | 每个 Agent 独立的短期和长期记忆 |
| `evoagentx/utils/workspace.py` | 每个 Agent 独立的文件目录和路径检查 |
| `evoagentx/hitl/` | 人类询问和关键操作审批 |
| `evoagentx/benchmark/` | 完成率、执行时间、评测 runner 和任务格式 |
| `evoagentx/evaluators/` | 任务完成判定与评分 |
| `evoagentx/optimizers/` | workflow 进化接口和优化器 |
| `evoagentx/storages/` | SQLite 存储和向量库接口 |
| `evoagentx/rag/` | RAG、Embedding、Retriever |
| `main.py` | CLI 入口 |
| `tests/` | 冒烟测试 |

## 已完成

- HKGAI（DeepSeek 兼容）API 已接入，模型为 `t2_hkgai-v3_fp8_1m_e7`。
- YAML 配置读取、Agent 构建和依赖注入已完成。
- 每个 Agent 会获得独立 workspace、长期记忆和工具列表。
- 不同 Agent 可以配置不同工具；未挂载的工具不会被该 Agent 调用。
- TaskPlanner 可以调用 LLM，把目标输出为 JSON 子任务列表。
- AgentManager 按 `role` / `capabilities` 把每个子任务分给对应 Agent。
- Agent-to-Agent 委派入口 `delegate()` 已完成。
- 群聊、私聊和任务结果 transcript 已实现，数据保存在内存中。
- Agent 执行前检索自己的长期记忆，执行后写回任务结果。
- 每个 Agent 使用独立本地目录，并阻止访问目录之外的路径。
- FileTool 已支持 read、write、append、update、delete。
- PythonInterpreter 已支持在 Agent workspace 内执行 Python。
- ActionAgent 已实现工具调用循环，并在删除等关键操作前调用 HITL。
- Task Completion Rate 和 Execution Time 两个指标类已完成。
- CLI 已支持 `demo` 和 `run "<目标>"`。
- 7 个冒烟测试已通过。

## 未完成

- 任务依赖 DAG、并行调度、失败重试和死锁检测。
- 子任务失败后的动态再分配。
- 歧义自动识别；当前 HITL 只处理预设的关键动作审批。
- 另一种 Agent 可用的互联网搜索工具后端。
- Git commit 和 Git push。
- 从模型输出抽取代码并自动运行测试。
- 向量记忆和嵌入检索；当前长期记忆只支持关键词匹配。
- 根据成功/失败生成反思并更新 Agent 策略。
- SEW 或其他 workflow 进化算法。
- Evaluator 和课程测试集适配；当前完整评测还不能运行。
- 消息持久化、实时聊天界面和 Gradio/Web UI。
- RAG。

## 运行

```bash
python3 main.py demo
python3 main.py run "你的高层任务"
python3 -m unittest discover -s tests -v
```

HKGAI 配置放在 `.env`，该文件不会提交到 Git：

```bash
HKGAI_API_KEY=你的key
HKGAI_BASE_URL=https://api1.hkgai.net/v1
HKGAI_MODEL=t2_hkgai-v3_fp8_1m_e7
```

