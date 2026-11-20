# v1.1 变更记录（2026-11-15，Mid_Test 实测后）

本次变更源于用课程 Mid_Test（3 个多智能体场景 × 2 个连续任务）对 v1.0 的实测。
完整测试证据在 `results/midtest-final/`（先读 [REPORT.md](results/midtest-final/REPORT.md)），
原始三轮运行分别保留在 `results/midtest-full|retry|retry2/`。

## 代码变更

1. **`evoagentx/models/hkgai_model.py`**：LLM 请求重试捕获范围由
   `(TimeoutException, NetworkError)` 扩为 `(TimeoutException, TransportError)`。
   原因：实测中网关偶发断连（`RemoteProtocolError: Server disconnected`）不在
   `NetworkError` 继承链内，导致子任务直接失败且无重试。`TransportError` 是
   `NetworkError` 的父类，涵盖断连/协议错误，属原意图的有界超集。单测 37/37 通过。

2. **新增 `scripts/run_mid_test.py`**：Mid_Test 驱动脚本。
   - 从测试集 Markdown 解析 4 个角色 prompt 与任务原文（不改编任务文本）；
   - 每场景构建独立 4-Agent 组，先发 Task 1 再对同一组发 Task 2（延续同一
     工作区/记忆，符合"同一组继续工作"协议）；
   - 无人值守 HITL 替身（澄清问题给通用授权回答、高风险操作一律拒绝、全部留痕
     `qa_log.jsonl`）；
   - `--no-search`（后端限流时禁用搜索）、`--max-tokens`、`--scenarios/--tasks`
     支持部分重跑。
   运行方式：`python -X utf8 scripts/run_mid_test.py --output results/<目录> --no-search`
   （需先 `cp .env.example .env` 并填入自己的 key）。

3. **新增 `scripts/judge_mid_test.py`**：按 Mid_Test README 建议的评审方式，
   把完整对话记录 + 全部交付物交给模型按五维 rubric 打分
   （任务理解/协作/完整性/质量/诚实性）。同模型族自评，仅供参考。
   运行：`python scripts/judge_mid_test.py --run-dir results/midtest-final --judge`。

4. **随附测试证据**（未改代码，供分析）：`results/midtest-final/`（6/6 任务完成的
   合并结果：transcript、44/44 子任务、157 个产物文件、LLM 评审明细）、
   `results/midtest-full|retry|retry2/`（原始三轮，含失败样本）。

## 实测暴露的已知问题（待优化，按优先级）

1. **搜索工具无失败退避/熔断**：Wikipedia 后端在本环境持续 HTTP 429 时，
   Agent 以换关键词方式重试直至步数耗尽，任务失败且下游全阻塞
   （见 `midtest-full/scenario_2/scenario_3`）。建议：search 工具记录连续失败数，
   超过阈值后在工具返回中显式提示"后端不可用，请改用内部知识并完成交付"；
   或在工具描述中写明该策略。

2. **推理模型需要更大 max_tokens**：`t2_hkgai-v3` 在长工具循环后出现过
   reasoning 耗尽、正文为空（`Agent 未返回有效输出`）或 JSON 被截断。
   实测 12288 仍不足（场景 1 task_2 的 qa 子任务），16384 后未复现。
   建议：默认调到 16384+，并把 `finish_reason=length` 显式暴露/触发重试。

3. **评审类任务无法读取他人产物**：工作区按 Agent 隔离是安全设计，但
   场景 3 task_2 的"打开 HTML 逐页验证"要求无法执行（risk 读不到 research
   写的文件），评审闭环断裂。建议：给 reviewer/qa 类角色增加只读共享区；
   或提示 Planner 把被审文件内容作为显式依赖输出传入评审任务。

4. **能力（capabilities）词汇无规范**：Planner 曾给任务加 `writing` 要求而
   research 无此能力，系统诚实拒绝（行为正确）但任务失败。建议：在 Planner
   系统提示中给出各 Worker 能力的规范取值表，或做近义匹配提示。

5. **工具步数上限是有效护栏但可被低效策略耗尽**：多次真实触发
   （QA 做 UI 端到端测试 39 步）。建议：接近上限时（如剩 3 步）注入系统提示
   要求收尾交付，而不是让模型撞墙后拿到通用失败文案。

## 复现实验的条件说明

实测固定条件：`t2_hkgai-v3_fp8_1m_e7` @ api1.hkgai.net，温度 0，
`--no-search`（首轮因 Wikipedia 429 全线失败，详见 REPORT），
场景 1/3 的 task_2 在携带 task_1 工作区与记忆的 runtime 中补跑（同组延续）。
复现时先跑 `python main.py demo` 与单测确认环境，再运行 Mid_Test 驱动。
