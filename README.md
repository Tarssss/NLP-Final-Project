# NLP Final Project — Multi-Agent Collaborative Platform

一个面向课程最终项目的多智能体协作平台框架。目标是把用户的高层指令转化为多个
Agent 之间可分解、可委派、可执行、可评测的任务流程，并保留记忆进化、HITL、
工具调用和独立工作区等扩展点。

本项目的目录结构参考 [ANative-Lab/EvoAgentX](https://github.com/ANative-Lab/EvoAgentX)
的模块划分：

```text
core / models / agents / actions / tools / communication / memory /
storages / rag / hitl / frameworks / optimizers / evaluators / benchmark
```

> 当前状态：**框架已搭建，部分链路已真实运行，功能尚未全部完成。**
> HKGAI 模型调用、任务分解、Agent 委派、群聊记录、文件/代码工具、个人记忆和
> 本地 workspace 已经接通；Docker 沙箱、联网搜索、Git、完整评测和进化优化仍需实现。

---

## 1. 当前开发状态

| 模块 | 当前状态 | 说明 |
|---|---|---|
| HKGAI 模型接入 | ✅ 已完成 | 通过 OpenAI 兼容的 `/chat/completions` 接口真实调用 |
| 配置与 Agent 构建 | ✅ 已完成 | YAML 配置模型、Agent 工厂、每 Agent 依赖注入 |
| 任务分解 | ✅ 基础完成 | LLM 输出 JSON 子任务；复杂 DAG/重试尚未完成 |
| Agent 委派 | ✅ 基础完成 | 按 role/capabilities 匹配；协商和冲突消解尚未完成 |
| 群聊/私聊 | ✅ 基础完成 | 内存 MessageBus + ChatSession + transcript |
| Agent-to-Agent 委派 | ✅ 入口完成 | `AgentManager.delegate()` |
| HITL | ✅ 基础完成 | 控制台确认 + 关键工具审批门 |
| 独立 workspace | ✅ 本地版完成 | 每 Agent 独立目录和越界校验；Docker 版未完成 |
| 个人长期记忆 | ✅ 基础完成 | 每 Agent 独立 JSONL，执行前检索、执行后写回 |
| 文件工具 | ✅ 完成基础能力 | read / write / append / update / delete |
| Python 执行 | ✅ 基础完成 | 在 Agent workspace 内运行 Python |
| 联网搜索 | ⏳ 未完成 | Tool 接口已存在，搜索后端未实现 |
| Git commit/push | ⏳ 未完成 | Tool 接口和 HITL 门已预留，Git 命令未实现 |
| 向量记忆/反思 | ⏳ 未完成 | 当前为关键词检索；向量库和反思闭环未实现 |
| workflow 进化 | ⏳ 未完成 | EvolutionPipeline 接口已预留，SEW 等优化器未实现 |
| 自动评测 | ⏳ 部分完成 | 指标和 EvaluationRunner 已有，Evaluator/测试集未实现 |
| CLI | ✅ 可用 | `demo` 和 `run "<goal>"` |
| Gradio/Web UI | ⏳ 未完成 | 课程不奖励复杂前端，暂保留 CLI |

更细的模块边界、接口和 TODO 清单见 [ARCHITECTURE.md](ARCHITECTURE.md)。

---

## 2. 已经搭建的框架

### 2.1 总体架构

```text
                         ┌──────────────────────────────┐
                         │ CLI / 未来的简单 Web 界面      │
                         └──────────────┬───────────────┘
                                        │
                         ┌──────────────▼───────────────┐
                         │ Config：llm_config + agents   │
                         └──────────────┬───────────────┘
                                        │
             ┌──────────────────────────▼──────────────────────────┐
             │ AgentManager：分解 → 匹配角色 → 委派 → 汇总           │
             └──────────────┬───────────────────────┬──────────────┘
                            │                       │
                  ┌─────────▼─────────┐   ┌─────────▼─────────┐
                  │ MessageBus / Chat  │   │ TaskPlanner       │
                  │ 群聊、私聊、HITL    │   │ 生成 JSON 子任务   │
                  └─────────┬─────────┘   └─────────┬─────────┘
                            │                       │
              ┌─────────────▼───────────────────────▼─────────────┐
              │ Agent A                  Agent B                  │
              │ workspace A              workspace B              │
              │ memory A                 memory B                 │
              │ tools A                  tools B                  │
              └─────────────┬───────────────────────┬─────────────┘
                            │                       │
                    ┌───────▼───────┐       ┌───────▼───────┐
                    │ HKGAI Model   │       │ Tools          │
                    │ DeepSeek 预留 │       │ file / python  │
                    └───────────────┘       │ search / git*  │
                                            └───────────────┘
     EvaluationRunner → Evaluator          EvolutionPipeline → Optimizer
     Task Completion / Execution Time      反思、选择、workflow 进化（未实现）
```

`*` 表示接口已存在但后端实现尚未完成。

### 2.2 API 真实调用链

HKGAI 不是写在示例脚本里的临时调用，而是在框架的模型层中统一接入：

```text
configs/default.yaml
  → evoagentx/config.py: Config.from_file()
  → Config.build_agents()
  → evoagentx/models/model_utils.py: get_llm()
  → evoagentx/models/hkgai_model.py: HKGAILM.generate()
  → Agent / ActionAgent / TaskPlanner
```

当前默认配置：

```yaml
llm_config:
  llm_type: HKGAILM
  model: t2_hkgai-v3_fp8_1m_e7
  base_url: https://api1.hkgai.net/v1
```

API key 只放在项目根目录的 `.env`，该文件已被 `.gitignore` 排除，不能提交到仓库。

### 2.3 Agent 运行时

`Config.build_agents()` 会为每个 Agent 注入：

- 独立的 `AgentWorkspace`
- 独立的 `LongTermMemory` 和 `MemoryManager`
- `FileTool` 与 `PythonInterpreter`
- `ApprovalManager` 和可选的 `HumanInTheLoop`
- 统一的 HKGAI 模型实例

`Agent.run()` 的执行顺序是：

1. 根据当前任务检索个人长期记忆；
2. 把系统提示、记忆和任务组装成模型输入；
3. 调用 HKGAI；
4. 将任务、输出和成功标记写回该 Agent 自己的记忆。

`ActionAgent` 进一步提供工具调用循环：

```text
LLM 选择工具 → 执行 Tool → 把 observation 回填 → 再让 LLM 决策 → 直到结束
```

删除文件、Git 推送等关键操作会先经过 HITL。

### 2.4 多 Agent 协作

`AgentManager.run_goal()` 已经实现基础协作流程：

```text
人类提交目标
  → TaskPlanner 调 HKGAI 分解为 JSON 子任务
  → AgentManager 按 role / capabilities 匹配 Agent
  → 在群聊中记录委派
  → Agent 在自己的 workspace 和记忆中执行
  → 群聊记录执行结果
  → 汇总结果和 transcript
```

同时提供：

- `ChatSession.human_message()`：人类向群组发消息
- `MessageBus.direct()`：Agent-to-Human 私聊
- `MessageBus.group()`：多 Agent + Human 群聊
- `AgentManager.delegate()`：Agent 再委派给另一个 Agent
- `AgentManager.ask_human()`：HITL 请求入口

---

## 3. 课程要求覆盖情况

### 2.1 Communication & Collaboration Topologies

| 要求 | 框架状态 | 尚缺功能 |
|---|---|---|
| 1-on-1 私聊 | ✅ `MessageBus.direct()` 已接线 | 接入 Telegram/Slack 或 Web 聊天 |
| 多 Agent + Human 群聊 | ✅ `ChatSession` + transcript | 实时消息流、多人并发 UI |
| 自主任务分解 | ✅ LLM 输出 JSON 子任务 | 依赖 DAG、并行调度、失败重试 |
| 角色协商 | ✅ role/capabilities 匹配 | 真正的多轮协商、冲突消解 |
| Agent 相互委派 | ✅ `delegate()` 入口 | 动态再委派策略、防循环 |
| HITL | ✅ 控制台 HITL + 关键动作审批门 | 细粒度风险策略、审批持久化 |

### 2.2 Agent Evolution & Workspace Isolation

| 要求 | 框架状态 | 尚缺功能 |
|---|---|---|
| 每个 Agent 独立记忆 | ✅ 独立 JSONL `LongTermMemory` | 向量检索、反思结构化 |
| 从成功/失败中学习 | ⏳ 记录了 success/output | reflection → skill/prompt 更新 |
| 能力随时间进化 | ⏳ `EvolutionPipeline` 接口 | SEW 等优化器、版本回滚 |
| 独立执行环境 | ✅ 每 Agent 独立本地 workspace | Docker/容器强隔离 |
| 防止数据泄漏 | ✅ workspace 路径越界校验 | 容器网络/资源限制、审计日志 |

### 2.3 Action Space

| 工具能力 | 当前状态 |
|---|---|
| 互联网搜索/检索 | ⏳ `SearchTool` 接口已预留，后端未实现 |
| 文件读取 | ✅ `FileTool(mode="read")` |
| 文件生成/写入 | ✅ `FileTool(mode="write")` |
| 文件更新 | ✅ `FileTool(mode="update")` |
| 文件追加 | ✅ `FileTool(mode="append")` |
| 文件删除 | ✅ `FileTool(mode="delete")`，需 HITL |
| Python 代码执行 | ✅ `PythonInterpreter` |
| 代码抽取/测试验证 | ⏳ Action 接口已预留 |
| Git commit/push | ⏳ `GitTool` 接口已预留，需 HITL |

### 2.4 File Format Constraints

FileTool 明确拒绝 `.pdf`、`.doc`、`.docx`、`.ppt`、`.pptx`，当前文档任务只处理
Markdown、纯文本和代码文件，不实现专有文档解析。

### 2.5 User Interface

当前提供极简 CLI：

```bash
python main.py demo
python main.py run "研究一个主题并生成 Markdown 报告"
```

没有实现 Gradio/Streamlit；课程明确不会因为复杂前端额外加分。

### 2.6 Standardized LLM Backbone

- ✅ HKGAI 真实接入：`t2_hkgai-v3_fp8_1m_e7`
- ⏳ DeepSeek 适配器只有接口
- ✅ MockLLM 仅用于离线测试
- ✅ 代码中没有 OpenAI/Anthropic 调用

---

## 4. 尚未开发的部分

以下内容目前是接口或占位，不是完整实现：

1. **任务编排深化**
   - 子任务依赖 DAG
   - 并行执行与超时控制
   - Agent 多轮协商、冲突消解
   - 失败重试与死锁检测

2. **沙箱隔离**
   - Docker 容器版 Sandbox
   - CPU/内存/网络限制
   - 跨 Agent artifact 显式共享

3. **外部工具**
   - 搜索 API
   - Git commit/push
   - 代码抽取与自动测试

4. **记忆与进化**
   - 向量检索/嵌入
   - 结构化 reflection
   - SEW / EvoPrompt / AFlow 等优化器
   - Agent 策略版本与回滚

5. **评测**
   - 课程闭集 Test Set 适配
   - Evaluator 完成判定
   - 失败归因
   - 多轮重复运行和消融实验

6. **界面**
   - 可选 Gradio/Streamlit 文本界面
   - 实时 chat、任务状态和 HITL 审批面板

代码中所有未完成点统一标记为：

```text
TODO(UNFINISHED): ...
```

---

## 5. 目录结构

```text
evoagentx/
├── core/           # Message、Registry、Parser、Logging、Exception
├── models/         # BaseLLM、Mock、DeepSeek、HKGAI
├── agents/         # Agent、ActionAgent、AgentManager、TaskPlanner
├── actions/        # Action、TaskPlanning、CodeExtraction/Verification
├── communication/  # MessageBus、ChatSession
├── tools/          # Tool、FileTool、PythonInterpreter、Search、Git
├── memory/         # ShortTermMemory、LongTermMemory、MemoryManager
├── storages/       # SQLite、VectorStore 抽象
├── rag/            # RAG / Embedding / Retriever 骨架
├── hitl/           # HumanInTheLoop、ApprovalManager
├── frameworks/     # Multi-Agent Debate 骨架
├── optimizers/     # SEW Optimizer、EvolutionPipeline
├── evaluators/     # Evaluator 接口
├── benchmark/      # 指标、EvaluationRunner、数据集接口
├── prompts/        # PromptTemplate
└── utils/          # AgentWorkspace、.env 加载
```

---

## 6. 运行方式

### 离线自检

```bash
cd /Users/tars/Documents/Codex/2026-11-06/new-chat/outputs/NLP-Final-Project
python3 main.py demo
python3 -m unittest discover -s tests -v
```

### 使用 HKGAI

先复制配置模板：

```bash
cp .env.example .env
```

在 `.env` 中填写：

```bash
HKGAI_API_KEY=你的key
HKGAI_BASE_URL=https://api1.hkgai.net/v1
HKGAI_MODEL=t2_hkgai-v3_fp8_1m_e7
```

然后运行：

```bash
python3 main.py run "你的高层任务"
```

如果暂时没有 API，把 `configs/default.yaml` 中的 `llm_type` 改为 `MockLLM`。

---

## 7. 开发约定

- 每个 Agent 的 workspace 和 memory 必须保持独立。
- 关键操作（删除、Git push、执行不受信任代码）必须经过 HITL。
- 文档任务只使用 `.md` 和 `.txt`。
- Agent 完成与否必须由验收条件或测试判定，不采信 Agent 自报成功。
- 所有模型调用统一走 `BaseLLM` 接口，便于 DeepSeek/HKGAI 切换。
- 每完成一个模块，补充对应测试，并同步更新 [ARCHITECTURE.md](ARCHITECTURE.md)。

