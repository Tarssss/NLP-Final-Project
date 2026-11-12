# 运行与验收指南

## 1. 安装与离线验证

在项目根目录按 README 建立虚拟环境并安装依赖。运行 `python main.py demo`；终端应给出产物目录，JSON 中 `score.completed` 为 true。该命令运行 4 个脚本化子任务，实际调用 Python、写入文件并依据独立规则验收。不是真实 LLM 实验。

运行 `python -m unittest discover -s tests -v`。如需同交付一致的 XML：先安装 `requirements-dev.txt`，执行 `python -m pytest -q --junitxml=results/tests.xml`。Git 未安装时有明确 skip，不应把 skip 算作通过。

## 2. HKGAI 配置

复制 `.env.example` 为 `.env`，填入 `HKGAI_API_KEY`。可同时设置 `HKGAI_BASE_URL`、`HKGAI_MODEL`。项目默认模型名来自原压缩包；账号实际可用模型仍须以网关为准。代码支持请求超时及 429/部分 5xx/网络错误的有界重试；401 不重试。不要把 `.env` 放入提交包。

`python main.py run "具体目标" --interactive` 执行真实任务。输出写入 `runtime/<run_id>/result.json`；文件工具使用 `runtime/<run_id>/workspaces/<agent>/`。缺少必要信息时 Planner 返回澄清问题；非交互模式产生 `needs_input`，不会编造答案。

## 3. 验收格式

```json
{
  "case_id": "C01",
  "goal": "用单一子任务返回 JSON 对象 {\"sum\":12}",
  "acceptance": [{"type":"json_equals", "value":{"sum":12}}]
}
```

输出型规则作用于所选子任务输出拼接；多个输出可能不是合法 JSON，因此精确 JSON 验收应选择单个子任务。`task_id` 可指定任务。文件型规则必须定位单一任务工作目录，例如：

```json
{"task_id":"compute", "type":"file_json_equals", "path":"summary.json", "value":{"sum":12}}
```

`python_unittest` 使用 `path` 指向可信测试文件；执行超时为 30 秒，零测试不通过。不要把模型生成的测试或宽松字符串包含检查当成强正确性证明；课程测试应由教师或评估者独立提供。未提供可机器验收的规则时保持未验证。

目前 `python_unittest.path` 相对于对应 Worker 的目录；适配实际课程集时，需要在自定义 `manager_factory` 中部署教师测试文件，再调用现有 EvaluationRunner。CLI 不会自动下载、复制或验证未知课程测试，交付也不宣称已建立不可篡改的评分沙箱。

## 4. 正式对比实验

拿到课程闭集后，将同一数据集保存在 `data/course_cases.json`，固定模型、温度、预算、工具和数据哈希，运行四个条件：

```powershell
python main.py benchmark data/course_cases.json --output results/multi_memory.json
python main.py benchmark data/course_cases.json --no-memory --output results/multi_no_memory.json
python main.py benchmark data/course_cases.json --single-agent --output results/single_memory.json
python main.py benchmark data/course_cases.json --single-agent --no-memory --output results/single_no_memory.json
```

每个 case 默认使用干净目录与空记忆；此设置研究任务内经验复用。研究跨任务学习时，应先在单独训练任务中积累 `--memory-dir`，冻结后复制到各条件，避免把测试答案写入初始记忆。每种设置至少记录完成/失败/未验证数、总耗时、每 case 耗时、工具轨迹和异常。真实多次运行的方差应如实报告；交付报告没有填造这些结果。

单 Agent 条件保留相同模型、步数预算、搜索配置和工具并集。若原 Worker 的这些设置不同，系统拒绝建立该对比，需先统一配置，防止静默改变实验条件。

## 5. 可选后端

Wikipedia 搜索默认不需要 key；Brave 需要环境变量 `BRAVE_SEARCH_API_KEY` 及 Agent 的 `search_config: {backend: brave}`。Git 需要 PATH 中存在 Git，以及 Agent 工作目录已经是独立仓库。配置中按需给 Worker 挂载 `git`，commit/push 使用 `--interactive` 审批。

Docker 需要安装服务，并提前 `docker pull python:3.11-slim`；将 `python_mode` 改为 `docker`。容器模式关闭网络，限制 CPU/内存/进程，挂载该 Agent 目录；挂载权限取决于主机配置。没有 Docker 时明确失败。当前环境仅验证了本地执行模式。

## 6. 报告与提交

`report/Project_Report_zh.md` 可以直接编辑。安装开发依赖后，`python scripts/build_report.py` 可依据当前验证记录重新生成 PDF。不要把旧报告数值套用到新实验。提交包不含虚拟环境、密钥、缓存或虚构团队信息；需要封面姓名/学号时再自行填写。

常见错误：找不到 Python 时使用完整解释器路径；`pydantic/yaml/httpx/sklearn` 缺失时安装 requirements；缺少 HKGAI key 时先运行离线 demo；访问越界说明路径不在当前 Agent 目录；`needs_input` 需要补充目标信息；Git skip 表示没有实际验证 Git，不能改写为 passed。
