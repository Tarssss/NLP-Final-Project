# NLP Final Project — Multi-Agent Collaborative Platform

面向课程最终项目的多智能体协作平台骨架，目录结构对齐
[ANative-Lab/EvoAgentX](https://github.com/ANative-Lab/EvoAgentX) 的
`core / models / agents / actions / tools / memory / storages / rag / hitl /
frameworks / optimizers / evaluators / benchmark` 分层，但实现是面向本课程
约束的精简版（DeepSeek/HKGAI 后端、每 Agent 独立沙箱、自动评测指标）。

> 当前是可运行的垂直切片：Mock LLM + 本地 workspace + 文件/Python 工具，
> 能跑通「加载配置 → 构建多个 Agent → 各自在独立目录执行 → 统计指标」的最小闭环。
> 未完成处统一用 `TODO(UNFINISHED)` / `NotImplementedError` 标注，
> 完整清单见 [ARCHITECTURE.md](ARCHITECTURE.md)。

## 目录结构

```text
evoagentx/
├── core/        # message / registry / parser / logging / exception 等基础设施
├── models/      # BaseLLM + Mock / DeepSeek / HKGAI 适配
├── agents/      # Agent / ActionAgent / AgentManager / TaskPlanner / Reviewer
├── actions/     # Action / TaskPlanning / CodeExtraction / CodeVerification
├── communication/ # MessageBus / ChatSession（群聊、私聊、HITL 消息）
├── tools/       # Tool / FileTool / PythonInterpreter / Search / Git
├── memory/      # ShortTermMemory / LongTermMemory / MemoryManager
├── storages/    # SQLite / 向量库抽象
├── rag/         # 文档 / 嵌入 / 检索骨架
├── hitl/        # HumanInTheLoop / ApprovalManager
├── frameworks/  # 可选协作框架（Multi-Agent Debate）
├── optimizers/  # SEW 等 workflow 进化优化器
├── evaluators/  # 运行结果 → 分数
├── benchmark/   # TaskCompletionRate / ExecutionTime / 数据集
├── prompts/     # 模板与提示词
├── utils/       # AgentWorkspace 等工具
└── config.py    # EvoAgentX 风格的总配置（llm_config + agents）
```

## 快速开始

```bash
python main.py demo           # 离线端到端自检
python -m unittest discover -s tests -v   # 冒烟测试
```

配置示例见 `configs/default.yaml`，默认使用 HKGAI。请把真实的 API key 放在
项目根目录的 `.env`（该文件已被 `.gitignore` 忽略，不会提交进仓库）：

```bash
HKGAI_API_KEY=sk-xxx
HKGAI_BASE_URL=https://api1.hkgai.net/v1
HKGAI_MODEL=t2_hkgai-v3_fp8_1m_e7
```

没有 key 时，可把 `default.yaml` 里的 `llm_type` 改成 `MockLLM` 做离线开发。

## 现状速览

- ✅ 已完成：数据契约、Mock LLM、HKGAI 真实后端（OpenAI 兼容）、
  群聊/私聊消息总线、LLM 任务分解、能力委派、工具调用循环、HITL 审批门、
  FileTool/PythonInterpreter、每 Agent 独立 workspace、SQLite 存储骨架、
  长期记忆 JSONL、HITL 控制台、指标计算、`main.py demo`、冒烟测试。
- ⏳ 未完成：DeepSeek 后端、任务规划与角色协商、Docker 沙箱、
  搜索与 Git 工具、向量记忆与反思闭环、workflow 进化优化器、评测数据集与 runner。

