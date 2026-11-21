# 最终复验报告 — 会议室使用情况仪表盘（必改项逐条复验）

- 复验人：QA（测试工程师）
- 日期：2026-11-16
- 复验对象（**均用 `shared_read` 从产出者工作区直读正本，非副本**）：
  - 必改项清单正本：`qa/review/acceptance-review.md`（SHA-256 `4f87eaa8d85a…`）
  - 任务6 交付（dev）：`dev/src/dashboard/aggregation.py`（`c20e18c44f3e…`）、
    `dev/src/dashboard/ui/{app.js,index.html,serve.py,README.md,test_evidence.md}`、
    `dev/src/dashboard/README.md`
  - 任务7 交付（lead）：`lead/docs/dashboard-spec.md`（`1a8b7aa9cd64…`）
- 复验方式：**亲自复跑**（非采信自述）。将 dev 正本导入本工作区后：
  - `python_interpreter` 真实启动 `serve.py`（`DASHBOARD_DB=demo.db`）+ 真实 HTTP 请求 + 独立 SQL/Python 复算；
  - `browser_check` 真实 Chromium 渲染 + 页面内同步 XHR 探针 + 截图（5 张，均 0 console 错误）。
- 副本校验：导入后本地副本哈希与 dev 声明**逐一致**（见 §4），确认复验针对当前正本。

---

## 1. 必改项逐条复验结论

| 编号 | 严重度 | 复验结论 | 证据（真实执行） |
|---|---|---|---|
| **MF-01** | High | ✅ **通过** | `GET /api/dashboard?from=2020-01-01&to=2020-01-05` → `low_usage_rooms==[]`、`high_usage_rooms==[]`、`recommendations` 仅 `CAPACITY_SUFFICIENT`（无 `LOW_UTILIZATION`）。真实 Chromium 探针确认 `api_low=0`。规格 §2.3/§3 M9·M10/AC7 已同步。 |
| **MF-02** | Medium | ✅ **通过** | 响应含 `busiest_slot_global={"start":"13:30","end":"14:00","count":26}`；独立复算（按 `slot_start` 聚合全部 active 时段命中）逐值一致 = 13:30(26)。前端 `index.html` 新增展示位、`app.js` 渲染，探针确认 `busyGlobal="13:30-14:00（26 次）"`。规格 §3.1/§4.3/§4.4/D10/AC8 已同步。 |
| **MF-03** | Medium | ✅ **通过** | `ui/test_evidence.md` 已改为显式固定区间 `2026-10-18~2026-11-16`；本复验对同一正本复跑得 `total=216 / hours=175.0 / cancel=37 / rate=17.1`，与证据文件**逐值一致**，不再随「今天」漂移。 |
| **MF-04** | Low | ✅ **通过** | 空区间 `notes` 长度 = 1（`["no bookings in range; cancellation_rate defaults to 0.0"]`），冗余重复已消除。 |
| **MF-05** | Low | ✅ **通过** | 直读 `app.js` 正本，`render()` 中孤立死代码 `$('busiestlot');` 已删除（源码含 MF-05 注释）。 |
| **MF-06** | Low | ✅ **通过** | 直读 `app.js` 正本，表格/列表/建议区全部改为 `createElement`+`textContent`；`innerHTML` 仅用于清空容器（`= ''`）。真实 Chromium 渲染 0 console 错误。`ui/README.md` 已写入安全约定。 |
| **MF-07** | Low | ✅ **通过（登记放行）** | 热力图全量拉取 `/api/bookings` 已在 `ui/README.md`「已知限制」显式登记，符合验收标准「登记即可放行」。 |
| **MF-08** | Low | ✅ **通过** | 直读 `app.js` 正本，`isoOffset()` 已改用 `setUTCDate`+`toISOString`（UTC），消除本地时区跨日偏差。 |
| **MF-09** | Low | ✅ **通过** | 建议规则对齐 §3.2：规则1 增加容量条件、规则2 聚合为单条 `LOW_UTILIZATION`、规则4 输出正常态 `NORMAL_CANCELLATION`。固定区间探针 `api_recs="LOW_UTILIZATION,CAPACITY_SUFFICIENT,NORMAL_CANCELLATION"`（`LOW_UTILIZATION` 仅 1 条，已聚合）。 |

**结论：9/9 必改项全部通过，无未通过项。**

---

## 2. 关键端到端测试（真实 HTTP + 独立复算）

服务：`python verify/src/dashboard/ui/serve.py --port 8123`（`DASHBOARD_DB=demo.db`），真实请求。

| # | 用例 | 期望 | 实际 | 结果 |
|---|---|---|---|---|
| 1 | 空区间 `low_usage_rooms` | `[]` | `[]` | PASS |
| 2 | 空区间 `high_usage_rooms` | `[]` | `[]` | PASS |
| 3 | 空区间建议不含 `LOW_UTILIZATION` | 不含 | 仅 `CAPACITY_SUFFICIENT` | PASS |
| 4 | 空区间 `notes` 条数 | 1 | 1 | PASS |
| 5 | 固定区间 `total_bookings` | 216 | 216 | PASS |
| 6 | 固定区间 `total_duration_hours` | 175.0 | 175.0 | PASS |
| 7 | 固定区间 `cancelled_bookings` | 37 | 37 | PASS |
| 8 | 固定区间 `cancellation_rate` | 17.1 | 17.1 | PASS |
| 9 | 固定区间 `busiest_date` | 2026-10-29(11) | 2026-10-29(11) | PASS |
| 10 | 固定区间 `busiest_slot`（按星期） | 周二 13:00-13:30(8) | 同 | PASS |
| 11 | 固定区间 `busiest_slot_global` | 13:30-14:00(26) | 同 | PASS |
| 12 | 独立复算 total（active+cancelled） | 216 | 179+37=216 | PASS |
| 13 | 独立复算 hours | 175.0 | 175.0 | PASS |
| 14 | 独立复算 cancel_rate | 17.1 | 17.1 | PASS |
| 15 | 独立复算全局最繁忙时段 | 13:30(26) | 13:30(26) | PASS |
| 16 | 400 日期非法 | 400 | 400 | PASS |
| 17 | 400 区间倒置 | 400 | 400 | PASS |
| 18 | 400 `room_id` 非整数 | 400 | 400 | PASS |
| 19 | 404 房间不存在 | 404 | 404 | PASS |
| 20 | 200 `room_id=2` 总预订 | 39 | 39 | PASS |

**20/20 通过。** 断言口径：20 条用例 = 20 条断言（每条用例 1 个判定），通过 20、失败 0。

> 复算脚本说明：首轮脚本中「独立复算全局最繁忙时段」一度报 FAIL（19:30(2)），经排查为**测试脚本自身缺陷**
> （误用 `max(key=-count)` 取到最小计数），非产品缺陷；改用与产品一致的 `min(key=(-count, slot))` 后复算得
> 13:30(26)，与 API 逐值一致。已如实记录，避免误判。

---

## 3. 真实 Chromium 渲染验证（browser_check）

| 截图文件 | 内容 | DOM 元素 | console 错误 |
|---|---|---|---|
| `final_render_full.png` | 默认区间全量视图 | 349 | 0 |
| `final_render_probe.png` | 默认区间探针（total=210/hours=169.0/cancel=36/rate=17.1/rows=5/recs=3/heat=168/low=5） | 349 | 0 |
| `final_render_fixed.png` / `final_render_fixed2.png` | 固定区间 2026-10-18~11-16 渲染 + 同步 XHR 探针（api_total=216/api_hours=175/api_cancel=37/api_rate=17.1/api_global=13:30-14:00(26)/api_low=5/api_recs=3 条） | 349 | 0 |
| `final_render_empty.png` / `final_render_empty_probe.png` | 空区间渲染 + 探针（api_low=0/api_high=0/api_notes=1/api_recs=CAPACITY_SUFFICIENT/api_global=null） | 336 | 0 |

- 页面标题：`会议室使用情况仪表盘`；真实 Chromium 渲染，非模拟。
- 前端展示值与后端 API **逐值一致**（固定区间 216/175.0/37/17.1/26）。
- 默认区间探针值 210/169.0/36/24 与「浏览器 today=2026-11-15」的 API 复算一致（`from=2026-10-17&to=2026-11-15`），
  证明 MF-08 的 UTC 默认值逻辑自洽（浏览器与后端同口径）。

---

## 4. 副本/正本哈希校验（复验前比对）

| 文件 | dev 声明哈希（前12位） | 本工作区副本哈希 | 一致 |
|---|---|---|---|
| `src/dashboard/aggregation.py` | `c20e18c44f3e` | `c20e18c44f3e` | ✅ |
| `src/dashboard/ui/app.js` | `d76464cc1171` | `d76464cc1171` | ✅ |
| `src/dashboard/ui/index.html` | `616cc92b4cc8` | `616cc92b4cc8` | ✅ |
| `src/dashboard/ui/serve.py` | （未声明） | `ff39b05ee3ef` | — |

> 副本与声明一致，确认复验针对当前正本，无分叉。

---

## 5. 遗留问题（不影响必改项关闭，供团队知悉）

| 编号 | 严重度 | 位置 | 问题 | 建议 |
|---|---|---|---|---|
| R-01 | Low | `lead/docs/dashboard-spec.md` §10「实现对齐状态」表 | 该表仍将 MF-01/MF-02/MF-04 标为「⚠️ 待对齐（责任方 dev）」，但 dev 正本代码**已修复**（本复验已证实）。规格 §10 状态表**滞后于实现**，构成文档-实现一致性残留偏差。 | 将 §10 表中 MF-01/02/04 三行状态更新为「✅ 一致」，责任方清空。属文档同步，非代码缺陷。 |
| R-02 | Low | `dev/src/dashboard/README.md` | 集成方式章节仍以「在 `server.py` 的 `do_GET` 增加分支」为主描述，实际实现为 `serve.py` 子类化 Handler（文末已加说明，但主描述与实现路径不同）。 | 建议将主描述同步为子类化方式，或明确标注「推荐方式 vs 实际方式」。功能等价，不影响验收。 |

> 说明：R-01/R-02 均为**文档同步类**低severity 项，不构成必改项未关闭；MF-01~MF-09 全部通过。

---

## 6. 最终判定

**通过（Pass）** — 9/9 必改项全部复验通过，20/20 端到端用例通过，真实 Chromium 渲染 0 console 错误，
指标经独立复算逐值一致，副本哈希与正本声明一致。

- 核心路径（日期过滤、频率/时长/利用率、总时长、最繁忙日期/时段/全局时段、取消率、错误码、前端渲染与交互）全部正确。
- 遗留 R-01/R-02 为文档同步类 Low 项，建议同批更新，但不阻断签发。

---

## 7. 工具受限说明

- 使用工具：`shared_read`（直读 8 个正本，全部成功）、`file_import`（导入 10 个正本，成功）、
  `python_interpreter`（真实起服务 + HTTP + 独立复算，成功）、`browser_check`（真实 Chromium，5 次，成功）、
  `file_tool`（写本报告，成功）。**无工具失败、无重试。**
- 未覆盖：多浏览器兼容性（仅 Chromium）、大数据量性能压测（MF-07 相关，已登记为已知限制）。
- 复算脚本首轮 1 处 FAIL 为脚本自身缺陷（非产品），已修正并如实记录（见 §2 说明）。
