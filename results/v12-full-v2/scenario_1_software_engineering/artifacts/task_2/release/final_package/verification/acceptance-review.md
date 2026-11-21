# 最终验收评审报告 — 会议室使用情况仪表盘

- 评审人：QA（测试工程师，本任务兼任验收评审）
- 日期：2026-11-16
- 评审对象（**均用 `shared_read` 从产出者工作区直读正本，非副本**）：
  - 任务2 交付：`dev/src/dashboard/aggregation.py`（SHA-256 `eed5ffc6ac1b…`）、
    `dev/src/dashboard/README.md`、`dev/src/dashboard/test_evidence.md`
  - 任务3 交付：`dev/src/dashboard/ui/{serve.py,app.js,index.html,style.css,demo.db,README.md,test_evidence.md}`
  - 任务4 交付：`qa/dashboard-e2e-report.md`（SHA-256 `1858a1fed91f…`）
  - 规格正本：`lead/docs/dashboard-spec.md`（SHA-256 `72e41310ecc5…`）
- 评审方式：**亲自复跑**（非采信自述）。将正本导入本工作区后：
  - `python_interpreter` 真实启动 `serve.py`（`DASHBOARD_DB=demo.db`）+ 真实 HTTP 请求 + 独立 SQL/Python 复算；
  - `browser_check` 真实 Chromium 渲染 + 页面内 JS 探针 + 截图（4 张，均 0 console 错误）。
- 复跑结论：**任务4 报告的 API 数值全部复现一致**（total=216、cancel_rate=17.1、
  busiest_date=2026-10-29(11)、busiest_slot=周二13:00-13:30(8)、room_id=2→39、空区间全 0）。
  前端渲染值与 API 逐值一致（total=216/hours=175.0/cancel=37/rate=17.1/rows=5/recs=6）。

---

## 1. 必改项清单（编号 / 位置 / 验收标准）

> 说明：以下为**必改项**（MF）。每条给出明确文件位置与可判定的验收标准。
> 严重度：High=阻断签发；Medium=签发前应改；Low=可登记为已知限制后放行。

### MF-01 ｜ 严重度：High ｜ 空区间「低使用房间」与建议口径错误（= 任务4 BUG-01，未修复）
- **位置**：`dev/src/dashboard/aggregation.py` → `get_dashboard()` 中
  `low_rooms = [r for r in room_list if r["utilization"] <= low_threshold]`（约第 150 行）
  及 M11 建议循环；口径冲突源：`lead/docs/dashboard-spec.md` §2.3 原则4 与 §3 M10。
- **问题（本评审亲自复现）**：请求 `GET /api/dashboard?from=2020-01-01&to=2020-01-05`（区间内 0 条预订）：
  - `low_usage_rooms` 返回**全部 5 个房间**（利用率 0.0 ≤ 20%）；
  - `recommendations` 生成 **5 条 `LOW_UTILIZATION`**（"利用率仅 0.0%，建议引导会议"）+ 1 条 `CAPACITY_SUFFICIENT`；
  - 前端「低使用房间」区列出全部 5 个房间（真实 Chromium 探针确认 `low=5`）。
  - 违反 §2.3 原则4「空结果集返回空数组」与 §1.1 目标「识别被闲置的房间」——无数据 ≠ 闲置。
- **验收标准**：区间内无 active 记录时，`low_usage_rooms == []` 且 `recommendations` 不含
  `LOW_UTILIZATION`；同时 `dashboard-spec.md` §3 M10 补充「区间内无 active 记录时返回空数组」。
  复测命令：`GET /api/dashboard?from=2020-01-01&to=2020-01-05` → 断言 `low_usage_rooms==[]`。

### MF-02 ｜ 严重度：Medium ｜ 规格 §3.1 要求的「全局最繁忙时段（不分星期）」未实现
- **位置**：`dev/src/dashboard/aggregation.py` → `busiest_slot` 计算（约第 130 行）；
  规格依据：`dashboard-spec.md` §3.1 末句「输出同时给出**全局最繁忙时段（不分星期）**与按星期的时段热力」。
- **问题（本评审独立复算）**：实现只输出按 `(weekday, slot_start)` 聚合的 `busiest_slot`
  （周二 13:00-13:30，count=8）；**未输出不分星期的全局最繁忙时段**。
  独立复算全局口径为 **13:30（count=26）**，与实现返回的 13:00-13:30(8) 是不同指标。
  规格与实现存在契约缺口（规格要求两个口径，实现只给一个）。
- **验收标准**：二选一并落文档——(a) 响应新增全局最繁忙时段字段（如
  `busiest_slot_global: {start,end,count}`）并复算一致；或 (b) 在 `dashboard-spec.md` §3.1
  显式登记「全局口径不实现，仅保留按星期口径」的设计变更。二者必居其一，不得两处各说各话。

### MF-03 ｜ 严重度：Medium ｜ 前端验证证据数值过期（文档-实现一致性）
- **位置**：`dev/src/dashboard/ui/test_evidence.md` §2/§3。
- **问题**：该文件记录默认区间为 `2026-10-17 ~ 2026-11-15`、总预订 `210`、总时长 `169.0`、
  取消 `36`；但本评审在 2026-11-16 复跑同一正本，默认区间为 `2026-10-18 ~ 2026-11-16`、
  总预订 `216`、总时长 `175.0`、取消 `37`。原因是默认窗口随「今天」滚动，证据文件未同步。
  证据文件与当前正本行为不一致，属文档-实现一致性缺陷。
- **验收标准**：重跑 `serve.py` 后按当前日期更新 `test_evidence.md` 全部数值，或改为
  「固定区间（显式 from/to）」的确定性证据，使数值可复算、不随日期漂移。

### MF-04 ｜ 严重度：Low ｜ 空区间 `notes` 冗余重复（= 任务4 BUG-02）
- **位置**：`dev/src/dashboard/aggregation.py` → `notes.append(...)` 两处（约第 108、125 行）。
- **问题（复现）**：空区间同时返回 `"no bookings in range; cancellation_rate defaults to 0.0"`
  与 `"no active bookings in range"`，前端拼接为「注：…；…」冗余。
- **验收标准**：空区间 `notes` 只保留一条语义完整的说明。

### MF-05 ｜ 严重度：Low ｜ 前端残留死代码（= 任务4 BUG-03）
- **位置**：`dev/src/dashboard/ui/app.js` → `render()` 中孤立语句 `$('busiestlot');`（约第 88 行）。
- **问题**：无赋值、无副作用的孤立语句，疑为重构残留（本评审读正本确认存在）。
- **验收标准**：删除该语句，`render()` 无孤立无副作用语句。

### MF-06 ｜ 严重度：Low ｜ 前端仍以 `innerHTML` 渲染用户数据（= 任务4 BUG-04）
- **位置**：`dev/src/dashboard/ui/app.js` → `render()` 的 `tr.innerHTML=…esc(r.name)…`、
  `fillList()` 的 `li.innerHTML=…esc(r.name)…`、建议区 `li.innerHTML=esc(r.text)…`。
- **问题**：均经 `esc()` 转义，**当前无 XSS 风险**（真实 Chromium 0 console 错误已确认），
  但与团队既定安全约定（BUG-02 修复声明「用户数据一律 createElement+textContent」）不一致。
- **验收标准**：统一改为 `createElement`+`textContent`；或由团队显式确认「转义后 innerHTML 可接受」
  并写入前端 README 约定。

### MF-07 ｜ 严重度：Low ｜ 热力图拉取全量明细，无范围参数（= 任务4 BUG-05，已披露）
- **位置**：`dev/src/dashboard/ui/app.js` → `renderHeatmap()` 的 `fetch('/api/bookings')`（无参数）。
- **问题**：拉取全库明细后客户端过滤；`/api/bookings` 无日期范围参数。已在
  `ui/README.md`「已知限制」登记，属已披露限制。
- **验收标准**：登记为已知限制即可放行；若数据量增长，后端补范围参数。

### MF-08 ｜ 严重度：Low ｜ 前端默认日期用浏览器本地时区（= 任务4 BUG-06）
- **位置**：`dev/src/dashboard/ui/app.js` → `isoOffset()`（`new Date()` 本地时间 + `toISOString()`）。
- **问题**：跨时区/跨日边界时默认区间可能与后端 `date.today()` 差 1 天（仅影响默认值展示）。
- **验收标准**：登记为已知限制，或改用服务器时间/UTC 计算默认值。

### MF-09 ｜ 严重度：Low ｜ M11 建议规则与规格 §3.2 存在偏差
- **位置**：`dev/src/dashboard/aggregation.py` → M11 建议循环（约第 155-185 行）；
  规格依据：`dashboard-spec.md` §3.2 规则1/2/3。
- **问题**：
  1. 规则1 要求「高使用房间**且其平均容量 < 平均参会规模**」才建议扩容；实现对所有
     `high_rooms` 无条件输出 `HIGH_USAGE`，未做容量条件判断。
  2. 规则2 要求聚合为一条「引导至低使用房间 X、Y」；实现为每个低使用房间各输出一条。
  3. 规格 §5 线框含「取消率 16.0%，处于正常范围」的正常态文案；实现仅在 >30% 时输出
     `HIGH_CANCELLATION`，无正常态文案。
- **验收标准**：逐条对齐 §3.2（补容量条件、聚合文案、正常态文案），或在规格中登记
  「简化实现」的设计变更并说明理由。

---

## 2. 复验结论（逐条对照任务4 缺陷编号）

| 任务4 编号 | 严重度 | 本评审复验 | 结论 |
|---|---|---|---|
| BUG-01 | Medium | 亲自复现（空区间 low=5、5 条 LOW_UTILIZATION） | **未修复，升级为必改 MF-01（High）** |
| BUG-02 | Low | 亲自复现（notes 两条） | 未修复 → MF-04 |
| BUG-03 | Low | 读正本确认 `$('busiestlot');` 存在 | 未修复 → MF-05 |
| BUG-04 | Low | 读正本确认 innerHTML+esc | 未修复 → MF-06 |
| BUG-05 | Low | 读正本确认无参数 fetch | 已披露 → MF-07 |
| BUG-06 | Low | 读正本确认本地时区 | 未修复 → MF-08 |

> 注：任务4 报告称「有条件通过」，本评审**同意其核心路径结论**（30 用例/55 断言复现一致），
> 但**不同意将 BUG-01 仅列为 Medium 后放行**——空区间把全部房间判为「闲置」并输出 5 条误导建议，
> 直接违背规格 §1.1 目标与 §2.3 原则4，应升级为 High 并在签发前修复。

---

## 3. 文档-实现一致性核对

| 项 | 文档声明 | 实现实际 | 一致 |
|---|---|---|---|
| 数据源 | 只读 rooms/bookings，不新增表（§2.1/D6） | 仅 SELECT，无写操作 | ✅ |
| 端点 | 单一 `GET /api/dashboard`（§4.1/D5） | serve.py 挂载该端点 | ✅ |
| 错误码 | 400 日期/倒置/room_id 非整数；404 房间不存在（§4.5） | 复跑逐条一致 | ✅ |
| 响应字段 | §4.3 结构 | 复跑字段齐全 | ✅ |
| 百分比/时长字段 | 数值 1 位小数、双字段（§4.4） | 一致 | ✅ |
| 空集 | 返回 0/空数组、busiest 为 null+note（§2.3/§4.4） | busiest=null ✅，但 low_usage 非空 ❌ | ⚠️ 见 MF-01 |
| 全局最繁忙时段 | §3.1 要求输出 | 未实现 | ❌ 见 MF-02 |
| 前端验证数值 | test_evidence.md 210/169.0/36 | 当前 216/175.0/37 | ❌ 见 MF-03 |
| 集成方式 | `src/dashboard/README.md` 称「在 server.py 加分支挂载」 | 实际 `serve.py` 用子类化 Handler 挂载 | ⚠️ 描述与实现路径不同（功能等价，建议 README 同步为子类化方式） |

---

## 4. 验收判定

**不通过（Not Pass）** — 存在 1 条 High 必改项（MF-01）未关闭。

- 核心路径（日期过滤、频率/时长/利用率、总时长、最繁忙日期/时段、取消率、错误码、
  前端渲染与交互）经本评审亲自复跑**全部通过**，指标逐值可复算，前端 0 console 错误。
- 但 MF-01（空区间口径）为 High：无数据区间输出 5 条误导性「低使用」建议，违背规格目标，
  且任务4 已报出但未修复、未升级严重度。
- 放行条件：修复 MF-01 并复测原用例；MF-02/MF-03 为 Medium，建议同批修复；
  MF-04~MF-09 可登记为已知限制后放行。

---

## 5. 截图存证（真实 Chromium，本工作区）

| 文件 | 内容 | console 错误 |
|---|---|---|
| `review_dashboard_full.png` | 默认区间全量视图 | 0 |
| `review_dashboard_probe.png` | 全量视图（探针） | 0 |
| `review_dashboard_probe2.png` | 显式区间 2026-10-18~11-16 渲染（total=216） | 0 |
| `review_dashboard_empty.png` | 空区间渲染 | 0 |
| `review_dashboard_empty_probe.png` | 空区间探针（low=5、recs=6、notes 两条） | 0 |

---

## 6. 工具受限说明

- 使用工具：`shared_read`（读 8 个正本文件，全部成功）、`file_import`（导入正本，成功）、
  `python_interpreter`（真实起服务 + HTTP + 独立复算，成功）、`browser_check`（真实 Chromium，成功）。
- 失败 1 次：首次 `subprocess` 用 `'python'` 启动报 `FileNotFoundError`，改用 `sys.executable` 后成功，
  未重试原路径。
- 未覆盖：多浏览器兼容性（仅 Chromium）、大数据量性能压测（MF-07 相关）。
