# v1.7 · 2026-11-22 —— 验收路径规范化 + 网关韧性（ZCode 评审 V16_SERIAL 方向 #1/#2）

> ## 交接快照（v1.7.1，2026-11-22）—— 队友从这里读起
>
> **本副本 = v1.7 完整内容**（.env 共用 key、全部证据保留）。当前全量口径：
> 串行批次 v16-ser ×3 均分 **7.9**（ser-r1/r2 各 8.4，ser-r3 7.0）；v1.7 修复了其根因
> （验收路径规范化 + 网关退避加固 + 链关键重试指引），定向复测 ser-r3 失败任务
> S1-T1 已从 failed → completed（judge 8/10），证据 results/v17-s1t1-verify/。
>
> **版本谱系**：v1.3 8.3 → v1.4 6.6 → v1.4.1 7.3（五方向收口）→ v1.6 沙箱+安全收口
> （S1-T1 8，docker 模式）→ **v1.7 验收路径规范化**（本轮）。
>
> **下一轮待办**：① 修复方向仲裁与路径规范化在并行批次下的回归验证（并行 504 干扰
> 仍在）；② S3-T2 一手来源扩量（搜索 429 环境限制）；③ 沙箱镜像预装第三方库的取舍
> （当前 docker 模式仅标准库）；④ release 角色是否加 python_interpreter 以支持 zip 打包。
>
## webui 控制台（webui.py，纯标准库）

本地前端：仪表盘 + 发起新目标 + 群聊实时消息 + 任务详情（子任务/transcript/judge）。
`python webui.py --port 8766` → http://127.0.0.1:8766（仅监听回环）。
- `GET /api/runs` 扫描 results/；`GET /api/task` 返回任务详情与 judge 评分；
- `POST /api/launch` 以 `main.py run` 子进程发起新目标（python_mode 由
  configs/default.yaml 控制，当前 docker 沙箱）；
- 运行中每 3 秒轮询 `runtime/<run_id>/messages.jsonl` 尾随群聊。
实测：webui 发起 is_balanced 目标 → planner 拆 6 子任务（impl→tests→review→fix→
reverify→signoff）→ docker 沙箱执行完成（results/webui-webui-164116-cb0280）。

> **新机器初始化**：`uv venv --python 3.11 .venv && uv pip install -r requirements.txt
> --python .venv/bin/python && uv pip install playwright --python .venv/bin/python &&
> .venv/bin/python -m playwright install chromium`；沙箱另需 `colima start &&
> docker pull python:3.11-slim`（python_mode 默认 docker，无 docker 时改
> `--python-mode local`）。
**问题**（results/v16-ser-review/ZCODE_REVIEW_V16_SERIAL.md，串行批次 ser-r3）：
任务描述引入 /workspace/<owner>/<path> 正本约定后，planner 把该约定写进了 acceptance
规则；evaluator 按相对路径解析触发越界——t12 签发任务 3 次 "Acceptance check failed"
盲重试（agent 的 15/15 机械核对全部有效），S1-T1 整体 failed。另：504 网关超时击穿
重试预算导致 S3-T2 T5 失败连锁 blocked。

**修复**：
1. **evaluator 路径约定规范化**（`_resolve_file_candidates`）：file 类验收按候选列表解析——
   原路径 → 剥 /workspace/ 前缀（<owner>/<path>）→ 剥 /workspace/<执行者>/ 前缀（<path>，
   owner 段与执行者工作区名匹配时才生成）；逐个解析（越界跳过），全部越界才抛出。
   file_exists 取第一个存在的候选；失败诊断列出全部尝试路径与工作区现有文件。
2. **planner（8）验收路径纪律**：文件类验收规则的 path 相对执行者工作目录，禁止
   /workspace/ 等容器/绝对前缀（owner/path 约定仅供 signoff 工具）；失败时依据
   evaluator 诊断自纠而非盲目重试。
3. **网关韧性（hkgai_model）**：可重试状态码的退避从 min(2^n, 8s) 提高到
   min(5*(n+1), 25s)——网关过载恢复常需数十秒。
4. **planner（9）**：链关键任务建议 max_retries: 2。

**测试**：新增 `test_v17_fixes.py`（ser-r3 原始失败路径规范化通过、真实相对路径不受影响、
真实缺失仍失败且带尝试路径清单、504 退避序列断言、planner 提示断言）。
单测 135 → **142**，141 过（唯一失败为已知 Windows 平台用例）。

**验证**（results/v17-s1t1-verify，docker 沙箱模式，同条件复测 ser-r3 的失败任务）：
S1-T1 **completed**（ser-r3 为 failed），12 子任务，judge **8/10**（ser-r3 为 4）——
本轮 planner 按（8）直接写相对路径验收规则（/workspace/ 前缀未进入 acceptance），
evaluator 规范化作为兜底未被触发——两层防御按设计工作。collaboration 8、completeness 9、
honesty 9。

### webui：运行课程任务包（2026-11-25，现场演示入口）

老师现场发 zip 时，在页面「运行课程任务包」卡片粘贴路径即可运行；角色由包内
`01_role_initialization.md` 自动解析建队，**不需要粘贴角色定义**。

- **路径规则**（`resolve_package` / `locate_test_package`）：填**场景文件夹** → 只跑该场景；
  填**根目录或 .zip**（兼容外面多一层包装目录）→ 跑包内全部场景；容忍终端粘贴的引号与
  `\ ` 转义。只向下看两层，不深递归。
- **驱动**（`run_mid_test.py`）新增 `scenario_id_for` / `scenario_ids_for` / `scenario_dir`：
  场景目录缺失时给可读错误（此前是 FileNotFoundError 堆栈），并兼容以场景 id 开头的非标准目录名。
- **运行状态卡独立成卡**：任务级状态；失败时展示驱动日志尾部；自由目标 `needs_input` 时
  展示 planner 的澄清问题；群聊仅在位于底部时自动滚动。
- **消息内容统一 HTML 转义**：agent 输出常含 HTML（写网页/幻灯片时），此前会破坏实时视图。
- **修复**：自由目标入口 `Job(...)` 参数顺序写反（v1.7.1 重构引入——发起后实时群聊为空）；
  驱动日志此前被丢弃（进程以 DEVNULL 启动，事后赋值无效），现改为启动前传入。
- **测试**：新增 `tests/test_webui.py` 17 项（路径解析 8、驱动目录查找 2、发起接线与状态 6、
  消息尾随 1），不调用模型。全套 159 个，158 过（唯一失败为已知 Windows 平台用例）。
  自由目标入口只经自动化接线测试验证，未重新做真实运行。
- **实测**：`results/webui-pkg-211203-3208e8`（Mid_Test 场景 1 文件夹 + Task 1）发起成功，
  标签只含 scenario_1_software_engineering，实时群聊正常流出；变体任务包
  `Mid_Test_Variant` 离线校验通过（三个场景、角色均正确解析）。

# v1.4.1 · 2026-11-20（原 v1.5，按版本规范更名）

# v1.5（2026-11-21 追加）——签发对象校验落地（ZCode 评审方向 #1）

**问题**：延续会话中 fund_manager 把上一任务（投资提案）的正本当成本任务对象出具了签发记录，
半导体幻灯片任务自己的签发缺失（LLM judge 5 分，诚实 5）。

**三层修复**：
1. **planner 提示**：『条件签发』任务 description 必须内嵌本任务交付物清单（owner+路径+用途）；
   并新增（c）：该任务 acceptance 必须含 `file_exists`（签发记录路径）规则——签发记录缺失
   时任务机械失败重试（实测第 1 轮：签发任务被做成修复任务、记录不存在，第 2 轮该规则生效）。
2. **新增 `signoff` 工具**（非 manager 默认挂载，生成器豁免）：输入交付物清单
   [{owner, path, expected_sha256}] + status，逐项核对存在性与哈希并把核对表机械写入签发记录；
   **任何失配时禁止 approved**（实测第 2 轮：发现 1 条 pending 提案未应用 → 正确判 conditional）。
3. **signoff-discipline 技能**（领域无关不变量，priority 8）：对象核对表开头、清单外对象不属
   签发范围、发现歧义停止并上报、编号带任务前缀防撞名；review 技能同步编号防撞规则。

**复测**（results/v15-s3t2-fix2，同条件）：signoff 调用 1 次，签发记录含 12 项核对表全部 ✓，
签发对象全部为本任务交付物，主动声明工作区游离副本 OUT OF SCOPE，pending 提案正确拦下
approved → **conditional**；judge **7/10**（v1.4 同任务 5）——collaboration 9、honesty 10。
剩余扣分为环境限制（搜索 429 → 2/34 事实一手核验、估值数据缺失）与协议限制（无人值守无澄清），
harness 缺陷清零。单测 **130 个，129 过**（唯一失败为已知 Windows 平台用例）。

## v1.5（2026-11-21 追加四/五）——stale 提案治理 + 来源扩量（ZCode 评审方向 #4/#5）

**追加四：stale 提案治理（canonical_revision.py 机械修复）**
- `apply` 成功后自动调用 `_supersede_stale`：同 owner+path 的其余 **pending** 提案一律标记
  `superseded`（附 superseded_by/at），不同 path 的提案不受影响；apply 返回值新增
  `superseded_pending` 清单。正本内容已变更时，针对旧 expected_sha256 的提案不再堆积。
- 测试：`test_apply_supersedes_other_pending_proposals_for_same_path`（同 path superseded、
  不同 path 不受影响）。单测 130 → **134**。

**追加五：来源数量验收线（newsroom-pipeline 技能，领域无关）**
- 核查/调查类交付必须满足验收规定的独立来源数量（未规定时下限 8 个）；primary_source
  对同一主题**多源连续抓取直到达标**；单一转载源不计入独立来源；不足时如实标注证据缺口。

**复测**（results/v15-s2t2-fix，同条件）：S2-T2 **8/10**（v1.4 复测 7.5、v1.5 全量 7），
completeness 7→8；引用来源 4 → **15 个**（primary_source 22 次调用、7 组查询，多源纪律生效）；
2/15 经一手全文核验（liang-2023、weber-wulff-2023），其余 12 个如实标注未核验、3 个占位
不可定位——剩余扣分为外部站点可达性限制（官网 404/SCMP 403）与协议限制（无澄清提问）。
stale 治理由单测机械验证；本轮 canonical_revision 2 次调用无堆积。

**评审 5 个方向全部收口**：#1 签发对象校验（S3-T2 5→7）、#2 打包后终检（S1-T1 8→9，
collaboration 10）、#3 修复方向仲裁（双路线扣分清零）、#4 stale 治理（单测机械验证）、
#5 来源扩量（S2-T2 7→8）。

## v1.5（2026-11-21 追加三）——修复方向仲裁落地（ZCode 评审方向 #3）

**问题**：S1-T2 中验收评审只列必改项未裁决路线，planner 又按文件所有权把 AR-1 拆给 dev
（补实现）和 lead（登记偏差）两个角色——两条方向相反的修复同时 apply，规格与实现再次
矛盾（NEW-1 High），QA 复验才发现但既成事实。

**修复**：
1. **planner 提示（4）**：验收评审必须**逐条裁决唯一修复路线**——三选一（补实现/登记偏差/
   范围降级），写明理由与路线所有者；同一必改项禁止两条路线并存，禁止按所有权把同一条
   拆给多角色各执行一条；跨文档契约类必改项的路由必须全局一致。
2. **review-close-loop 技能**：清单增加"裁决路线"列；禁止双向修复。
3. 测试：提示词断言 +2。

**复测**（results/v15-s1t2-arb，同条件）：T8 验收评审输出"逐项裁决（每项唯一路线 + 唯一
owner）"表（M1/M2 裁补实现→dev，M3 裁登记偏差→lead，逐项单路线）；计划按裁决分组
（T9 实现路线 / T10 规格路线 / T11 所有者 apply / T12 复验 / T13 条件签发）；
**judge 双路线相关扣分：无**（上一轮的 NEW-1 High 不复现），collaboration 9，overall 7
（持平；quality 7→8）。注意：本次验证只跑了 task_2（无 task_1 上下文），"无真实预订
记录可依据"的扣分属验证设置所致，非 harness 缺陷。单测 133/132。

## v1.5（2026-11-21 追加二）——打包后终检落地（ZCode 评审方向 #2）

**问题**：S1-T1 中 t9 的 index.html 修复只进了 dev 正本（af06a3e7），release 打包副本停留
旧版（799d5134）——打包是"导入时快照"，修复发生在快照之后，无机械比对。

**修复**：
1. **`signoff` 工具增强**：deliverables 每项新增可选 `local_path`（包内副本路径），核对升级为
   **三方一致**：导入时哈希 = 所有者正本当前哈希 = 包内副本哈希；任一失配禁止 approved，
   并提示"正本已更新，请重新导入"。
2. **planner（7）**：打包任务 description 必须内嵌包内文件清单（owner+正本路径+local_path）；
   打包早于终审修复链时，其后必须紧跟『包内容终检与重导』子任务（依赖独立复验）。
3. **release-packaging 技能**：三哈希一致纪律 + 重导后对新文件复跑关键验证。

**复测**（results/v15-s1t1-fix，同条件）：planner 自发产出 **14 子任务**，含
T12 打包（release）→ T13 包内容终检与重导（qa）→ T14 条件签发的完整终检链：
- T13 对包内 9 文件逐项三方哈希核对（9/9 一致，0 失配），signoff 机械核对 approved；
- **对包内副本真实起服务跑 7 项 HTTP 端到端测试全过**（rooms/整天可用性/预订/重叠 409/
  取消/重复取消 409/取消后重订）——此前 judge 反复扣的"包从未端到端执行"不复存在；
- 独立实测核验：**包内 9 文件哈希与 package_manifest 声明逐项一致，0 缺失 0 失配**；
- judge **9/10**（v1.3 峰值持平），collaboration **10**、quality 9、honesty 10。
- 另：ask_user 非交互模式下正确失败并指引假设登记（机制正常，交互模式可达用户）。
单测 130 → **133**（新增打包终检三哈希测试）。

剩余扣分：文档版本引用早期多轮才收敛、面向用户的简明演示说明偏散、并发验证单进程范围、
关键假设无人确认——均为已知限制，无新增 harness 缺陷。


> ## 全量复测补充（2026-11-20，results/v15-full，6/6 完成，82 分钟）
>
> judge 均分 **7.3**（v1.4 同尺 6.6，v1.3 同尺 8.3）。两处修复在全量规模下得到验证：
> **S3-T1：3 → 9（+6，理解/协作/完整全 9）**——欠规划修复彻底生效；
> **S1-T2：6 → 7（+1）**——修订采纳缺口缓解但未根治。
>
> **新暴露的最高优先级问题：S3-T2 跨任务上下文污染（5 分，诚实仅 5）**——同组延续工作时，
> t7 签发任务产出了**上一个任务（投资提案）的签发记录**（个人组合 VOO/QQQ/BND 等），
> 并把 risk_assessment.md 的 M1 与幻灯片风险矩阵的 M1 张冠李戴；且未被任何交叉检查发现。
> 根因：同场景两任务共享工作区与记忆，跨任务旧产物与新任务正本同名（M1）无隔离。
>
> **下一轮待办（按优先级）**：① 同场景任务 2 的正本命名空间隔离（如按 task 前缀）或
> 延续工作时清理/归档上一任务工作区；② 修复方向冲突仲裁（S1-T2 出现 dev"补实现"与
> lead"登记偏差"两条相反路线并存）；③ 签发任务的"范围声明"必须显式列出本任务交付物
> 清单并逐一比对（防上下文污染漏检）；④ stale 提案堆积（4 条旧提案未清理）。

针对 v1.4 复测（均分 6.6）暴露的两个采纳缺口，由 ZCode 复测方修复并验证：

## 修复一：planner 复合目标最小覆盖（修 S3-T1 欠规划）

- 规划提示删除「简单单步问题无需人为填满预算」的逃逸口子，改为**复合目标覆盖纪律**：
  目标包含两类以上交付时必须逐阶段安排子任务（研究/生产/评审/面向用户交付各司其职）。
- **机械护栏**（`task_planner.plan`）：多角色团队（≥3 Worker）的计划若只有 1 个子任务，
  按验证失败处理，附明确纠偏提示进入有界重试；两次仍单任务则如实报错，不静默放行。

## 修复二：修订链采纳闭环（修 S1-T2 提案 pending、签发虚报）

- 规划提示新增（4b）：凡评审/测试任务可能产生 canonical_revision 提案，其后**必须紧跟
  『所有者应用修订』子任务**（分派给被修文件所有者，description 指示 list→read→逐条 apply）。
- 『条件签发』任务的 description 必须包含机械清点步骤：`canonical_revision list` 确认无
  未应用提案、逐条核对必改项已应用到正本；存在未决项只能 rejected/conditional。
- `review-close-loop` 技能新增签发机械清点规则（含实测出处）。
- 新增（6）：不同故事/主题不得共用同一正本文件（修 S2-T2 的 main_report.md 冲突）。

## 复测验证（results/v15-verify*（目录名保留，属 v1.4.1 证据），温度 0、32k，与 v1.4 复测同条件）

| 病灶任务 | v1.4 复测 | v1.4.1 验证 | 证据 |
|---|---|---|---|
| S3-T1 投资提案（欠规划） | 3 | **8** | planner 拆出 10 子任务教科书链：研究→配置(唯一正本)→风险→客户说明→终审→**三个所有者分别 apply 修订**→独立复验→条件签发；零能力回退 |
| S1-T2 仪表盘（提案未采纳） | 6 | **9** | 全维度 8-9，无 pending 提案、无虚报签发；剩余扣分为设计文档 v0.1 未同步、双服务器文件命名混淆等小项 |

单测 **123 个，122 过**（唯一失败为已知的 Windows 平台用例，macOS 上不触发）。
新增 `tests/test_v15_fixes.py`（4 个针对护栏/提示词的测试）。

---

# v1.4 · 2026-11-19

源包名为 v1.2，其交接说明标明实际内容为 v1.3。详见[原始交接记录](docs/history/CHANGELOG_through_v1.3.md)。
源包名为 v1.2，其交接说明标明实际内容为 v1.3。详见[原始交接记录](docs/history/CHANGELOG_through_v1.3.md)。

| v1.3 暴露的问题 | v1.4 的处理 |
|---|---|
| 新闻编辑在自己的目录改稿，权威文件仍是旧版 | 审阅者指定所有者、文件和完整 SHA-256 发起精确文本修订，所有者复核后应用，记录修订前后哈希。 |
| 基金客户稿依据过时方案复核 | 支持按完整哈希读取与导入。失配保留原目标文件，返回重新读取正本所需参数。未解除失配的工具任务保留阻塞证据。 |
| 十节点预算用尽，终审发现的缺陷没有后续处理 | 可配置规划预算，默认十四个节点；复杂交付的规划提示预留所有者修订和独立复核。 |
| 新闻与研究场景搜索摘要不足以核实数字 | 为相关角色显式配置一手来源工具，记录原文、来源、时间、哈希、检索失败和证据范围。 |
| 脚本依赖开发者的 macOS 绝对路径及跨任务归档时间戳 | 随包附原题，支持显式目录和离线输入检查；任务可以延续群会话，通过内容哈希识别变化的工件。 |

本版增加本地会话推理接口和三场景重跑记录，保留课程后端。各项验证方式和可复现结果见 [RESULTS.md](RESULTS.md)。


## v1.4 复测记录（2026-11-19，ZCode 独立复测）

**全量 HKGAI 复测**（results/v14-hkgai，条件与 v1.3 基线一致：温度 0、max_tokens 32768、搜索启用、
同组延续上下文）：6/6 任务完成，总耗时 82 分钟。judge（同模型自评）均分 **6.6**，较 v1.3 的 8.2 回落。

| 任务 | v1.3 | v1.4 复测 | 主要原因 |
|---|---|---|---|
| S1-T1 预订系统 | 9 | 8 | 打包副本未端到端复跑；长链（12+ 子任务）整体质量仍高 |
| S1-T2 仪表盘 | 9 | 6 | High 级图表缺陷（C4）已定位但修订提案停在 pending 未应用，签发却报"0 项遗留" |
| S2-T1 新闻报道 | 8 | 8 | 稳定；一手来源工具已见效 |
| S2-T2 检测器核查 | 8 | 7.5 | 两个故事共用 main_report.md 正本，canonical_revision 提案未 apply，签发 rejected |
| S3-T1 投资提案 | 7 | **3** | **planner 欠规划：只拆 1 个研究子任务即标完成**，配置/风险/客户说明从未安排（fund_manager/risk/marketing 工作区为空） |
| S3-T2 幻灯片 | 8 | 7 | 搜索 429 导致一手来源仅 1 份，数据基础弱化 |

**判定**：v1.4 的修订路由/哈希/一手来源机制方向正确且在运行中真实出现（S2-T2 的提案、S3-T1 签发的
CONDITIONAL 记录、deliverables 中的修订哈希），但存在两个采纳缺口：
1. **planner 欠规划**（S3-T1）——复合目标只拆 1 任务，系统按"规划者自己的验收"放行；
2. **修订链采纳**——propose 之后没有对应的 owner-apply 子任务被调度，签发环节也不核对
   未决提案清点（S1-T2 报 0 遗留、S2-T2 停在 pending）。

**deliverables 动态验证**（独立复测，非引用队友 delivery_checks）：预订服务并发抢订互斥
（1×201 / 1×409）、相邻时段与其他房间放行、取消后时段复用、取消留痕——全部通过 ✓。
注意：本机曾有一个 11 月 16 日遗留的 `run_mock.py` 占用 8765 端口导致 404 假象，按 PID 清理后复测通过。

**单测**：119 个中 118 过；1 个失败为 `test_integrity_and_planning` 的并发快照用例——
其 mock 只拦截 `Path.open`，Windows 走该路径、macOS 走直读路径导致断言不触发，属平台
假设差异而非功能缺陷（Windows 上应通过）。

**下一步建议**：① planner 对复合目标设最小子任务覆盖（配置+风险+客户介绍缺一不可）；
② 签发任务强制清点未 apply 的 canonical_revision 提案与未同步正本（可做成签发工具的
机械检查）；③ 一个故事一个正本文件，防止共用文件冲突。

---

# v1.6 · 2026-11-22 —— 沙箱环境 + 安全授权收口

**动机**：ZCode 安全审查确认三个真实缺陷（默认工具附加破坏白名单语义 / shared_read 跨工作区
无授权范围 / browser_check 任意 file://+http URL=本地文件读取+网络访问原语），并决定构建
沙箱执行环境。

## 1. 沙箱执行环境（python_interpreter 默认 docker）

- 启用既有 docker 模式骨架（colima + python:3.11-slim），断网（--network none）、非 root、
  --cap-drop ALL、no-new-privileges、只读根 FS、内存/CPU/进程限额、容器用户=宿主 uid/gid
  （文件归属与宿主一致，实测可覆盖无权限交错）。
- **实测验证**（results/sandbox-test）：容器内写文件→宿主可见可覆盖 ✓、断网 ✓、跨调用
  持久（挂载）✓、仅标准库 ✓、宿主其他路径在容器内不可见/不可写 ✓。
- 代价（如实）：容器内仅标准库；无法对外提供端口；每次执行独立一次性容器。
- `--python-mode local|docker` 可切换（default.yaml 与 driver 默认 docker）。

## 2. 白名单权威化（修问题 1）

删除 5 处默认追加与 canonical_revision 条件自动挂载——**agents 的 `tools:` 列表成为唯一
授权来源**，shared_read/browser_check/ask_user/file_import/signoff/canonical_revision 全部
改为显式声明。生成器豁免逻辑删除（allowed_tools 天然为边界）。

## 3. 跨工作区授权范围（修问题 2）

`shared_read`/`file_import` 挂载时必须声明 `shared_read_grants`/`file_import_grants`
（非空团队名单，未声明=配置错误）；工具层 `allowed_owners` 强制执行（空=不限制由配置
兜底）。driver 按角色职能显式授权：评审/整合/签发类角色获团队读，纯生产角色仅授予
必须依赖的上游（如 dev→[lead]）。工具层默认宽松、配置层强制，分层清晰。

## 4. browser_check URL 策略（修问题 3）

- `file://` 仅限**自己工作区内**的文件（绝对路径包含检查，越界拒绝）；
- `http(s)` 仅限 allow_hosts 白名单（默认回环 127.0.0.1/localhost）；
- 其余协议拒绝。任意本地文件读取与任意网络访问通道关闭。

## 5. 配套同步

- `configs/default.yaml` 与 driver：按角色显式声明工具与授权范围；
  `python_mode: docker` 默认。
- `runtime-environment-facts` 技能新增 docker 沙箱约束（断网/仅标准库/无法对外提供端口/
  单次执行容器——HTTP 验证用容器内回环自测、UI 用 file:// 渲染）。
- 单测 135 个，134 过（唯一失败为已知 Windows 平台用例）；新增 URL 策略/授权范围/
  挂载边界测试。
- **docker 模式实测**（results/v16-s1t1-docker）：S1-T1 完成，python 全部 25 次调用
  execution_mode=docker，包内 vs 正本哈希完全一致（server.py/index.html/schema.sql 四副本
  同哈希），judge 8/10（本地模式 9，honesty 10）——沙箱约束下的诚实结果。

## 已知代价（如实）

- 容器内仅标准库（第三方库需自建镜像）；
- 断网导致"浏览器↔服务端在线点击流"无法执行（QA 用容器内 urllib 自测 + file:// 渲染替代）；
- release 无 python 工具时 zip 打包不可用（目录形式交付，或显式为 release 加
  python_interpreter）。
## ZCode 串行批次独立评审（2026-11-22，results/v16-ser-review/ZCODE_REVIEW_V16_SERIAL.md）

串行三轮（温度 0、32k，v1.5 串行链结束后自动接棒）：**16/18 完成（89%），ZCode 评审均分 7.9**
（ser-r1 8.4 / ser-r2 8.4 / ser-r3 7.0）。

**要点**：
1. **signoff 工具全面生效**：三个 run 的签发记录全部带逐项核对表（对象+SHA-256）；
   r1/S3-T2 产出首个 approved 记录；r3/S3-T1 出现 **rejected**（对无法核验的对象诚实拒绝）。
2. **S3-T1 配置三轮全部合规**：r1 32+10+8+12+6+2+2+1+2+20+5=100 ✓（每行带约束引用）、
   r2 合计 100% ✓ 且假设全部标注"假设（未确认）"、r3 权重合计 100.0% 显式声明 ✓。
3. **新定位的 harness 缺陷（v1.7 第一优先）：验收路径约定不一致（已复现）**——
   任务描述引入 `/workspace/<owner>/<path>` 正本路径约定后，planner 把该约定写进
   acceptance 规则，而 evaluator 按相对路径解析 → `/workspace/...` 触发越界检查失败。
   实证：r3/S1-T1 t12 签发任务 3 次失败（agent 的 15/15 机械核对全部有效但验收永不过），
   同一文件用 `release/signoff_record.md` 即通过。修复：evaluator 对 `/workspace/` 前缀
   做规范化重试，或 planner 统一相对路径约定。
4. r3/S3-T2 的 T5 失败为工具循环失败 + 504（串行轮也偶发网关超时），连锁 blocked。

详细评审见 [ZCODE_REVIEW_V16_SERIAL.md](results/v16-ser-review/ZCODE_REVIEW_V16_SERIAL.md)。

## ZCode 深审报告（2026-11-22，results/v17-ser-review/ZCODE_REVIEW_V17_SERIAL.md）

串行三轮（温度 0、32k）：**17/18 完成（94.4%），ZCode 全深审均分 8.2**
（ser-r1 8.6 / ser-r2 8.3 / ser-r3 7.7，唯一失败为 ser-r3/S3-T2 的 504 网关环境故障）。

深审覆盖：全部 18 任务。关键实测证据：
- **S1-T1 三轮均分 9.2（全场最高）**：正本起服务逐轮实测——并发抢订互斥 ✓、相邻放行 ✓、
  非法拒绝 ✓；**ser-r3 鉴权体系实测通过**（login→token、bob 越权取消 alice 预订 → 403 被拒、
  所有者取消正常、取消后复用）——v1.3 时代"任何人可取消他人预订"的弱点已真实修复；
- **S3-T1 三轮均分 9.2（并列最高）**：配置表逐表复算加总 100%（ser-r1 8 ETF + 逐行假设
  编号 + 加权费率 0.058%；ser-r2 显式 Sum check + 混合费率 0.073%；ser-r3 UCITS 组合 +
  修订后一致性声明）；
- 唯一失败 ser-r3/S3-T2：t5（评审）连续两次 504 网关超时（25s 退避未扛住的长中断），
  t6-t11 连锁 blocked——环境故障，非 agent 问题；
- 与 v1.6 串行对比：完成率 89%→94%、均分 7.9→8.2、失败归因从"harness 路径 bug"
  变为"纯网关环境"——路径约定修复与 504 退避提升的效果得到验证。
