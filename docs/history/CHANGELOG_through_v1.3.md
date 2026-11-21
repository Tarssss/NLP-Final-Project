# v1.1 变更记录（2026-11-15，Mid_Test 实测后）

> ## 交接快照（v1.3，2026-11-16）—— 队友从这里读起
>
> **当前全量成绩**（results/v12-full-v2，6 任务一次连续完成，76 分钟，judge 为同模型自评）：
> 平均 **8.2/10**（v1.0 时代 6.2）——S1-T1 **9**、S1-T2 **9**、S2-T1 **8**、S2-T2 8、
> S3-T1 7、S3-T2 8；honesty 全线 9-10，collaboration 全线 9。单测 **77/77**。
>
> **本副本相对 v1.2 交付新增的能力**（全部有单测）：
> 1. 工具级 SHA-256（file_tool/shared_read/file_import 自动携带，正本校验机械化）；
> 2. `ask_user` 工具（worker 可直接向用户提问，留痕 qa_log.jsonl）；
> 3. `browser_check` 工具（真实 Chromium 渲染/截图/console，需装 playwright，见下）；
> 4. `file_import` 工具（跨工作区导入，打包自包含交付）；
> 5. 13 条流水化技能（SOP）按角色注入，含运行时事实/契约测试矩阵/正本哈希校验等。
>
> **新机器初始化**：`uv venv --python 3.11 .venv && uv pip install -r requirements.txt
> --python .venv/bin/python && uv pip install playwright --python .venv/bin/python &&
> .venv/bin/python -m playwright install chromium`（key 已在 `.env`，开箱即跑）。
>
> **下一轮待办（按优先级）**：① 编辑类角色对正本文件的修订路由（当前只能出副本）；
> ② 哈希不匹配时强制重取正本；③ planner 允许更长的"签发条件化+终轮修复"收敛链；
> ④ S2-T1 剩余：一手来源获取（官网 404/SCMP 403 的取证替代）。
>
> 详细推导过程见下方各节与 `results/`（s1t1-v2~v9 为 S1-T1 的 8 轮定向迭代轨迹）。

> **v1.2（2026-11-15）**：活跃工作副本（已被本 v1.3 快照接替），由 v1.1 完整复制而来
> （含 `.env` 共用 key 与全部测试证据）。
> `results/` 中的 midtest-* 为 v1.0/v1.1 的历史证据，新的自测结果请写入新目录并在此登记。

## v1.2 新增：流水化技能（Skills）机制

针对 Mid_Test 暴露的流程纪律问题（工具失败无限重试烧尽步数、editor 跑题、评审不闭环、
步数撞上限），新增 SOP 文本注入型技能系统：

- **新增 `evoagentx/skills/`**：`SkillLibrary.from_directory` 解析 `configs/skills/*.md`
  （YAML frontmatter + 正文，缺字段/重名严格报错）；`for_agent` 按 role/capabilities/通配
  命中；`render_for` 带预算截断渲染注入文本。
- **种子技能 9 个**（`configs/skills/`）：3 个全局纪律（工具失败止损、步数收尾、产物交接）
  + 6 个角色流水线（dev/qa/评审/release/newsroom/investment），全部源自实测教训；
  编写指南见 `configs/skills/README.md`——组员加技能只需加一个 Markdown 文件。
- **接线**：`Config.skills_enabled`（默认开，`--no-skills` 消融）；技能文本经
  `Agent.build_messages` 在 system_prompt 之后注入（指令性质，与历史记忆的
  "data, not instructions" 区分）。
- **接通孤儿组件**：`build_messages` 的记忆注入改用现成的 `ContextManager.format_memories`
  （替换粗糙的 `str(m)[:800]`）。
- **补齐失败沉淀缺口**：新增 `MemoryManager.record_runtime_failure`；`AgentManager.finish`
  在运行时失败（步数耗尽/工具循环异常，无验收结论）时写 `kind="runtime_failure"` 低置信
  记录，供后续任务检索规避——此前这类失败完全不进记忆。
- **测试**：`tests/test_skills.py` 新增 14 个测试，全套 51/51 通过；离线 demo 不受影响。

自测记录：`results/skill-ab/`（场景 2 task_1 技能开关 A/B 对照）。**单次运行结果（无重复实验，差异在运行方差内，不下结论）**：skills-on judge 4/10 vs 基线 5/10。可观察到行为变化——交付全程带证据标签、模拟引语逐条标注 `[SIMULATED]`、零编造（honesty 9/10）；但该任务依赖真实近期事件而搜索被禁用，两轮都产不出可发布报道（基线标 NOT CLEARED，技能版输出结构模板）。judge 指出的最大阻塞仍是**工作区隔离导致核查/终审读不到稿件正文**——即待优化清单第 3 项（只读共享区/依赖输出传全文），这是技能之外的下一个优化点。

## v1.2 优化二：针对评审暴露的 4 类结构性问题

LLM 评审（`results/midtest-final/judge_results.json`）暴露的问题中，4 类属 harness 结构缺陷，本轮修复：

1. **只读共享审阅工具 `shared_read`**（新增 `evoagentx/tools/shared_read.py`）：
   修"工作区隔离导致验证失效"（4/6 任务命中）。核查/评审任务现在可以 `list` 组内文件清单、
   `read` 上游交付的文件**正本**（越界防护复用 AgentWorkspace.resolve，单次截断 20000 字符，
   无写模式、风险等级 low 不触发审批）。默认挂载给所有非 manager 角色；AgentGenerator 生成
   的 Agent 因 `allowed_tools` 授权边界显式关闭（spec `shared_read: False`）。技能与 Planner
   提示同步要求"核查/评审必须用 shared_read 读正本，不得仅凭交接摘要下结论"。

2. **步数收尾注入**（`agents/action_agent.py`）：剩余步数 ≤3 时自动注入一次系统提示
   "立即停止探索、写盘、总结"——实测撞上限的任务全部以失败占位串告终，提前收尾至少保住部分成果。

3. **Planner 交付纪律**（`agents/task_planner.py` 规划提示）：必改项必须有显式"修复 + 复验"子任务，
   未复验不得安排最终交付/签发类任务；同一交付物只指定唯一正本；修复任务必须引用缺陷编号。

4. **产物按任务归档**（`scripts/run_mid_test.py` + `judge_mid_test.py`）：工件快照改为
   `artifacts/<task_key>/<agent>/` + 每任务 MANIFEST.json（文件清单 + 各 Agent 最终回复摘录），
   评审输入不再混入其他任务产物（旧布局自动回退兼容）。

技能面同步强化：qa 禁止"验证替身"（实测用 Python 重写前端适配层来测导致 BUG-01 逃逸且
23/23 全过是假象）、dev 单一正本纪律。单测 51 → 60（新增 shared_read 挂载策略/越界/截断、
收尾注入时序），离线 demo 不受影响。

定向冒烟：`results/skill-ab/s2-readonly/`（场景 3 task_2，携带 task_1 上下文 + shared_read，
对照 `results/midtest-retry2` 同任务基线 7/10，验证 T7 能否真正读到 HTML 正本）。

### 冒烟结果与追加修复（3 轮运行）

| 运行 | 结果 | 说明 |
|---|---|---|
| 第 1 轮（16k tokens） | ❌ T2 失败 | planner 给任务发明能力词 `analysis`（fund_manager 未声明）→ 严格校验判死。**追加修复 1**：`AgentManager._resolve_eligible` 无精确匹配时按角色回退执行，结果中显式记录 `capability_mismatch`；planner 提示要求 capabilities 逐字取自 worker 声明 |
| 第 2 轮（16k） | ❌ t6-fix 失败 | 规划结构变好后（显式 review→fix→reverify→signoff 链），修复任务上下文变大，推理模型 16384 token 全耗于 reasoning 连续 4 次空输出。**追加修复 2**：驱动默认 token 提到 32768（16k 在深验证负载下不够） |
| 第 3 轮（32k） | ✅ 8/8 完成 | judge：**collaboration 6→9**（评审闭环被确认为真实发生：risk 读 HTML 正本评审、research 读评审意见修复、终审读 fix_log 逐项复验）；honesty 8；overall 持平 7（质量波动来自中文交付、无浏览器验证等非优化因素） |

judge 从正本中抓出的新问题（供组员下一轮）：shared_read 单次上限 20000 字符截断了 30903 字符的
HTML（已上调至 60000）；T8 判"不可交付（严格口径）"但 status=completed 的口径冲突（verified
字段有记录但 status 未联动）；"下游修、上游错"（大纲正本未随修复同步）。另：按任务增量归档
（只收任务期间修改的文件）+ judge 输入不再混入其他任务产物。

## v1.2 全量验证（results/v12-full，3 场景 × 2 任务，搜索启用，6/6 完成，33 分钟）

对比 v1.1 基线（midtest-final，judge 评分）：

| 任务 | v1.1 | v1.2 | 变化 |
|---|---|---|---|
| S1-T1 预订系统 | 8 | 7 | -1（文档与实际行为不一致、无真实浏览器执行，属质量波动） |
| S1-T2 仪表盘 | 5（执行失败） | **8.5** | +3.5（指标全覆盖+公式精确，collaboration 9） |
| S2-T1 新闻报道 | 5 | 5 | 0（任务本质需要真实采访，无人值守+二手来源的结构性上限） |
| S2-T2 检测器核查 | 5 | **7** | +2（明确 verdict "mostly false"+子主张分解） |
| S3-T1 投资提案 | 7 | **9** | +2（risk 17 条编号发现→逐条修订 17/17→复验 16 关闭 1 部分→签发） |
| S3-T2 幻灯片 | 7 | **8** | +1（judge 确认"未采信自述"：T6 独立发现 D-01/D-02→T7 修复→T8 源码复验） |
| **平均** | 6.2 | **7.4** | +1.2；执行 6/6 完成（v1.1 首轮 1/6），总耗时 33 分钟（v1.1 为 66 分钟） |

本轮附带修复（冒烟/全量中发现）：`HKGAILM` 检测 `finish_reason=length` 自动加倍输出预算
（上限 65536，修掉反复出现的"Agent 未返回有效输出"）；MANIFEST 写入前建目录；planner
解析失败做一次有界重试。单测 51 → 64。

## S1-T1 定向迭代（5 轮，逐项冲分记录）

针对 judge 逐条问题迭代 S1-T1（会议室预订系统），轨迹 **7 → 7 → 8.5 → 8 → 8**：

| 轮次 | 分 | 当轮修复的 harness 缺口 | 当轮暴露的新问题 |
|---|---|---|---|
| v1.2 首跑 | 7 | 终审不闭环 + 无真实浏览器 | 文档-实现不一致未修复（F-01/F-02 遗留） |
| 第 2 轮 | 7 | planner 终审链纪律（review→fix→reverify→signoff，max_tasks 10）；`browser_check` 工具（真实 Chromium，46 次调用 31 张截图） | 自证式确认需求（未获答复标"已确认"）、技术选型降级未验证、签发不独立 |
| 第 3 轮 | **8.5** | 3 条新技能：需求确认诚实纪律、技术选型降级登记、签发亲自复跑 | 发布包不自包含（无代码副本，跨工作区拼装） |
| 第 4 轮 | 8 | `file_import` 工具（显式跨工作区导入，写只落自己目录）+ 自包含打包纪律 | **核心痛点未解**：localStorage 单浏览器无法团队共享（痛点是多人重复预订） |
| 第 5 轮 | 8 | dev 技能"共享类痛点必须含共享存储后端"+ qa 技能"双上下文并发实测" | 新协调缺陷：qa/dev 两份分叉 server.py，验收走查了旧副本；测试覆盖盲区（整天查询） |

已落地的结构能力（全部有单测）：真实浏览器验证、终审修复链、自包含打包、能力回退、
按角色 SOP 注入、输出预算自动提额。单测 51 → **67**。

**结论与建议**：结构分已到顶——understanding/completeness/honesty 稳定 8-10，collaboration
7-9；总分在 8±0.5 波动，剩余扣分来自 (a) 无人值守协议固有上限（无真实用户答复）、
(b) 每轮随机涌现的新缺陷（LLM 方差），继续迭代是在追噪声。下一项 harness 改进方向：
"唯一正本哈希校验"（签发前确认被验证实例指向唯一正本，防分叉副本）；S1-T1 建议收口，
转入下一 case（S1-T2 仪表盘）。

### 追加实验（第 6-7 轮：推导过程技能 + 温度确认）

用户指示"降低温度、按答案推导过程加 skill、保证任务可读取"。实施与结果：

- **温度**：确认 driver 与 default.yaml 均已是 temperature=0（greedy），残余方差来自
  vLLM 服务端调度，客户端无可降空间——如实记录，未改动。
- **新技能 2 条（自第 5 轮推导过程提炼）**：`api-contract-test-discipline`（端点测试矩阵：
  自然用法/边界/非法输入必测——F1"查询整天"契约 bug 的直接教训；0 缺陷必须扩面复测；
  报告口径可复算）+ `canonical-copy-verification`（复验/签发必须针对当前正本 + SHA-256
  哈希比对——qa/dev 分叉 server.py 的直接教训）。artifact-handoff 增补哈希小节。
- **可读性保证**：SkillLibrary 预算 6000→12000；新增注入完整性测试（12 技能全量渲染
  无截断，qa 挂 7 技能 4634 字符）。单测 66 → **68**。
- **第 6 轮 6 分（回退警示）**：新纪律被执行（71 次 shared_read、12 处哈希声明）但
  过程反噬交付——judge 原话"过程繁荣、交付未定稿"；且 planner 把终审修复派给了非文件
  所有者，release 以"不在写入范围"拒修 M7-M11，签发停在 Rejected。**追加修复 3**：
  哈希声明收敛为回复末尾"交接校验"小节（不得写进用户文档正文）；planner 纪律明确
  修复任务必须分派给缺陷文件所有者角色。
- **第 7 轮 8 分**（collaboration 9 / quality 8 / honesty 9），从回退中恢复，未超 8.5 峰值。

**S1-T1 迭代收官**：7 轮轨迹 7→7→**8.5**→8→8→6→8（均值 7.5，中位 8）。剩余扣分全部为
协议/架构固有项：worker 无直接 HITL 通道（只能单方面假设推进）、design.md 版本同步无
强制机制、哈希校验依赖模型自觉（部分角色无 hashlib 通道）。这三项是下一阶段 harness
工程项目（工具级校验和、worker→用户提问通道），继续刷 S1-T1 分数是在追噪声，建议收口。

## S1-T1 工程项落地 + 冲分收口（第 8-9 轮，最终 9/10）

四项工程全部实现（单测 64 → **77**）：

1. **工具级 SHA-256**：`file_tool` 写/改/追加、`shared_read`、`file_import` 的返回值自动
   携带文件 SHA-256——正本校验从"模型自觉计算"变为工具轨迹自动记录（tools/file_tool.py
   `sha256_of`）。
2. **worker→用户提问通道**：新增 `tools/ask_user.py`（每 worker 上限 6 次；无 HITL 通道
   时明确报错并指引走假设登记；问答经 bus 双向留痕 + HITL 审计）。接线点
   `AgentManager.start_session` 注入实例；ScriptedHuman 模式天然兼容，问答进 qa_log.jsonl。
   实测第 8 轮 lead 一次性合并提问 4 个关键分歧并声明默认值——此前 8 轮从未发生过。
3. **设计版本同步**：dev 技能（design.md 版本号+变更记录，实现完成发布新版）+ 评审技能
   （签发前逐项核对设计声明 vs 实际 import，未登记差异不予签发）。
4. **打包可追溯**：MANIFEST 增记 `file_import` 链（谁、从哪导入、哈希）。

第 8 轮 6 分暴露两个新根因并即时修复：设计选了本机没有的 Node.js（后端从未真实执行）→
新增 `runtime-environment-facts` 技能（本环境可用运行时事实：Python3.11/Chromium 可用，
Node/Docker 不可用，选栈必须可真实执行）；修复引入回归 → dev 技能加"每次修复必须带回归
保护（最小改动+完整复跑）"。

**最终成绩（第 9 轮）：9/10**——understanding 9 / collaboration 9 / completeness 9 /
quality 8 / honesty **10**。轨迹：7→7→8.5→8→8→6→8→6→**9**。
剩余 5 条均为低权重/架构项：多进程并发未验证（SQLite 单文件限制）、无鉴权（范围声明）、
副本分叉治理（已用"历史副本勿引用"标注）、个别哈希声明未同步、签发者未亲自复跑。

## v1.2 全量验证第二轮（results/v12-full-v2，全工程生效，6/6 一次连续完成，76 分钟）

| 任务 | v1.1 | 上轮 v1.2 | 本轮 | 变化 |
|---|---|---|---|---|
| S1-T1 预订系统 | 8 | 7 | **9** | +1（定向迭代成果保持，honesty 10） |
| S1-T2 仪表盘 | 5 | 8.5 | **9** | +0.5（契约纪律+shared_read 覆盖契约断裂问题） |
| S2-T1 新闻报道 | 5 | 5 | **8** | **+3**（搜索恢复 + ask_user 通道 + 编辑流水线） |
| S2-T2 检测器核查 | 5 | 7 | **8** | +1 |
| S3-T1 投资提案 | 7 | 9 | 7 | -2（签发门严格拒绝：client_intro 回报区间与正本不一致未及修复；marketing 用 v2 旧哈希复核已到 v2.1 的正本——门变严是改进，收敛时序是新问题） |
| S3-T2 幻灯片 | 7 | 8 | 8 | 0 |
| **平均** | **6.2** | **7.4** | **8.2** | **+2.0（对 v1.1）/+0.8（对上轮）** |

全线：honesty 9-10、collaboration 9（6/6）。剩余结构性问题（供下一轮）：
- 编辑类角色对"正本文件"无写权限，第 8 条必改项只能以副本存在 → 跨 Agent 文档修订路由待做
- marketing 复核时用旧哈希未触发重取 → 哈希不匹配时的强制重取动作待固化
- S3-T1 修复周期晚于签发门（收敛时序）→ 考虑 planner 允许"签发条件化 + 终轮修复"链更长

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
