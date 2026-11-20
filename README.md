# NLP Final Project：多 Agent 协作系统

在原压缩包的 EvoAgentX 风格骨架上补全，保留 Manager + 专用 Worker 结构，加入依赖调度、重试、检索、工具与独立验收。不采用多 Agent Debate，不需要另装上游 EvoAgentX 包。

## 快速运行（不需要 API 密钥）

需要 Python 3.10+；本次使用 Windows / Python 3.11。从本项目目录执行：

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -X utf8 main.py demo
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

在原交付工作区可以复用 `..\.venv\Scripts\python.exe`。Linux/macOS 使用 `python3` 和 `.venv/bin/python`。

`demo` 是**脚本化离线集成验证**：真实调用 Python 工具、执行任务依赖、写文件并验收；决策由固定 fixture 提供，不能作为 HKGAI 能力或课程完成率。输出到新的 `runs/demo-*` 目录；可用 `--output 新目录` 指定路径，已有目录不会被覆盖。

## 真实模型运行

```powershell
Copy-Item .env.example .env
# 编辑 .env，填入自己的 HKGAI_API_KEY。
.\.venv\Scripts\python.exe -X utf8 main.py run "编写统计单词频率的程序，并通过边界测试验证" --interactive
```

默认使用 HKGAI，模型和网关从 `.env` 或适配器默认值读取。`configs/default.yaml` 包含 researcher、executor、reviewer 三个 Worker。缺少密钥时明确报错，不会自动切换 Mock。

- `--interactive`：允许澄清以及文件删除、Git commit/push 审批；不启用时拒绝需审批操作。
- `--no-memory`：完全关闭个人记忆读取与写入。
- `--no-skills`：关闭按角色注入的流水化技能 SOP（消融实验用）。
- `--single-agent`：一个 Agent 持有原 Worker 的能力及工具并集，执行同一任务流程。
- `--memory-dir runtime/shared-memory`：显式复用跨次记忆。默认各次运行隔离，防止旧产物或测试记忆污染结果。

## 流水化技能（Skills）

`configs/skills/*.md` 定义按角色生效的 SOP（工具失败纪律、步数收尾纪律、各角色流水线等），
Agent 执行前按角色/能力命中的技能文本会注入其提示词；任务运行时失败（步数耗尽等）会沉淀为
低置信经验供后续检索。新增技能只需按 [技能编写指南](configs/skills/README.md) 加一个 Markdown
文件，不用改代码。

## 独立验收

```powershell
python main.py benchmark data/sample_cases.json --output results/hkgai_example.json
```

示例不是课程正式闭集。支持 JSON 数组、`{"cases": [...]}`、JSONL；字段是 `case_id`、`goal`、`acceptance` 和可选 `metadata`。支持文本包含/相等/正则、JSON 相等、文件存在/内容/JSON 以及可信 `unittest` 文件。详见 [运行指南](docs/RUN_GUIDE.md)。

自然语言条件与空验收条件保留为**未验证**，不计完成。Planner 提议的子任务验收用于运行期修正；正式完成率必须来自数据集独立提供的验收。每个 case 使用新工作目录，保留失败和异常。

## 文本检索

```powershell
python main.py rag docs "任务依赖" --top-k 3
```

支持 TXT/Markdown，使用 scikit-learn TF-IDF 字符 n-gram 与余弦排序。这是**词法向量检索**，不是神经语义检索。返回来源、字符偏移和分数；索引可保存为 JSON。长期记忆复用该实现，结构化反思仅由验收结果触发。

## 执行边界

文件工具检查路径越界，每个 Agent 有独立目录和记忆，依赖输出显式共享。**本地 Python 使用当前用户权限，不是安全沙箱**，仍可访问目录外文件或网络；工具审批不能拦截任意 Python 的全部副作用。`python_mode: docker` 提供可选容器限制，需要 Docker 和预拉取的 `python:3.11-slim`，不可用时失败，不自动回退。

Wikipedia/Brave 搜索适配器已实现。Git 工具使用系统 Git，作用域限定 Agent 仓库；commit/push 要求审批。当前交付未完成 HKGAI、在线搜索、Docker 的真实外部运行；Git 集成测试因本机缺少 Git 而跳过。详细证据与限制见报告。

## 交付内容

- [中文作业报告](report/Project_Report_zh.md) / [PDF 报告](output/pdf/Project_Report_zh.pdf)
- [运行指南](docs/RUN_GUIDE.md) / [系统架构](ARCHITECTURE.md)
- `results/validation_summary.json`、`results/tests.xml`：实际测试与环境记录。
- `results/offline_demo/`：离线结果、消息、工作产物和记忆。
- `docs/original/`：原始说明；`docs/SOURCE.md`：输入来源及边界。

核心依赖在 `requirements.txt`；报告和 pytest 依赖在 `requirements-dev.txt`；`requirements-tested.txt` 记录主要包实测版本，不是跨平台完整锁文件。
