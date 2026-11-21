# 评审报告 — 必改项清单（文档-实现一致性专项）

评审人：技术负责人（lead）
评审日期：2026-11
评审对象（均为 `shared_read` 直读的**当前正本**，非副本）：
- 代码正本：`dev/server.py`、`dev/booking.py`、`dev/db.py`、`dev/static/app.js`、`dev/tests/test_api.py`、`dev/README.md`
- 文档正本：`lead/design.md`（设计）、`release/USER_GUIDE.md`（面向用户指南）
- 复验报告：`qa/reverify_report.md`、`qa/defects.md`

> 说明：任务原文中的 `develop` / `docs` 工作区在本环境**不存在**，实际对应工作区为
> `dev`（代码）与 `lead`（设计文档）、`release`（用户指南）。本报告按实际正本评审。

---

## 0. 正本哈希核对（评审前）

| 文件 | 工作区 | SHA-256 前 12 位 | 与交接声明一致 |
|---|---|---|---|
| `server.py` | dev | `eaf66857e8f8` | ✅ |
| `booking.py` | dev | `51402391eeb0` | ✅ |
| `db.py` | dev | `c15c7cc7b4ce` | ✅ |
| `static/app.js` | dev | `926dbff3c1c1` | ✅ |
| `tests/test_api.py` | dev | `b346fe99c4b1` | ✅ |
| `README.md` | dev | `de5429c3eda1` | — |
| `design.md` | lead | `ae6899cfb49a` | — |
| `USER_GUIDE.md` | release | `2f9d95b59b0a`（v1.0） | ⚠️ 见 MF-01 |
| `USER_GUIDE.md` | dev | `e3497b266c64`（v1.1） | ⚠️ 分叉 |

**分叉声明**：`USER_GUIDE.md` 存在两版——`dev` 工作区 v1.1（`e3497b266c64`）与
`release` 工作区 v1.0（`2f9d95b59b0a`）。面向用户正本以 **release 工作区为准**，
dev 副本为待采纳的修订稿。此分叉是 MF-01 的根因。

---

## 1. 必改项清单（编号 / 问题 / 严重度 / 必改或建议 / 验证方式 / 文件所有者）

| 编号 | 问题 | 严重度 | 必改/建议 | 验证方式 | 文件所有者 |
|---|---|---|---|---|---|
| **MF-01** | `release/USER_GUIDE.md` 正本仍为 **v1.0**，§10「已知限制」仍写「高并发场景下冲突校验存在极小的竞态窗口（同一瞬间两人抢同一时段，理论上可能都成功），小团队日常使用无影响」——与 BUG-01 实测（10 并发即稳定复现 2 条 active）**直接矛盾**。修订内容已存在于 dev 工作区 v1.1，但**未落到面向用户正本**。 | **High** | 必改 | 直读 release 正本 §10 原文 + 对照 `qa/reverify_report.md` BUG-05 实测证据 | **release** |
| **MF-02** | `release/USER_GUIDE.md` §11「验证状态说明」数据过期：写「`unittest` 6/6 通过」，而修复后实际为 **9/9**（`dev/fix_evidence.md`、`qa/reverify_report.md` 均记 9 tests OK）；且 §11 缺少 BUG-01/02/03/04 修复后的 4 项验证行。 | Medium | 必改 | 对照 `dev/fix_evidence.md`「Ran 9 tests, OK」与 `qa/reverify_report.md` §3 | **release** |
| **MF-03** | `release/USER_GUIDE.md` §6「预订规则」未包含实现新增的「**日期不能是过去的日期**」校验（BUG-03 修复），与实现 `booking.py::parse_date(allow_past=False)` 不一致；用户按指南操作会漏知该规则。 | Medium | 必改 | 对照 `dev/booking.py` L44-52 与 `dev/USER_GUIDE.md` v1.1 §6 | **release** |
| **MF-04** | `lead/design.md` §3.2 数据模型**未登记** BUG-01 修复新增的部分唯一索引 `uq_bookings_active_slot ON bookings(room_id,date,start_min) WHERE status='active'`（实现 `db.py` 已建），设计-实现不一致，且无 DESIGN_CHANGE 变更记录。 | Medium | 必改 | 对照 `dev/db.py` UNIQUE_INDEX 与 design.md §3.2 索引清单 | **lead** |
| **MF-05** | `lead/design.md` §2 F2 校验规则仅列 5 条，**未登记**实现新增的第 6 条「拒绝过去日期」（BUG-03），设计-实现不一致。 | Medium | 必改 | 对照 `dev/booking.py::create_booking` 校验链与 design.md §2 F2 | **lead** |
| **MF-06** | 接口契约三方不一致：`design.md` §5 API 表将 `GET /api/availability` 错误码仅列为「400 日期非法」，而实现（`booking.py::get_availability`）在 `room_id` 不存在时返回 **404**，`dev/README.md` 已列「400 日期非法 / 404 房间不存在」。design.md 缺 404，与实现及 README 不一致。 | Low | 必改 | 对照 `dev/booking.py` L96-99、`dev/README.md` API 表、design.md §5 | **lead** |

**必改项合计：6 条**（High 1 / Medium 4 / Low 1）。

---

## 2. 建议项（非阻断，登记备查）

| 编号 | 问题 | 严重度 | 必改/建议 | 文件所有者 |
|---|---|---|---|---|
| SG-01 | `design.md` §5.2 示例响应字段不完整：availability 示例未含实现实际返回的 `capacity`/`location`；POST 示例未含 `created_at`。属描述不完整（非矛盾）。 | Low | 建议 | lead |
| SG-02 | 分叉清理：`dev/USER_GUIDE.md`(v1.1) 与 `release/USER_GUIDE.md`(v1.0) 并存，MF-01 修复后应删除 dev 副本，避免下游再取到过期版本。 | Low | 建议 | release + dev |

---

## 3. 已核对一致、无需修改的项（避免误报）

- 技术栈：design.md §4.1（Python 3.11 标准库 + sqlite3 + 原生 HTML/JS）与实现 import 完全一致。
- 目录结构：design.md §4.3 与 dev 工作区实际文件布局一致。
- API 路径/方法/成功码：`/api/rooms`、`/api/availability`、`/api/bookings`(GET/POST)、`/api/bookings/{id}`(DELETE) 与 design.md §5、README 三方一致（除 MF-06 的 404 缺项）。
- 数据模型字段：rooms/bookings 字段、类型、约束与 design.md §3 一致（除 MF-04 的索引缺项）。
- 时间存储口径：`start_min`/`end_min` 分钟数、冲突判定 SQL 与 design.md §3.2 一致。
- 代码正本无必改项：`qa/reverify_report.md` 已对 BUG-01/02/03/04 逐条真实执行复验通过，无回归（9/9 unittest + 端到端 API + 真实 Chromium）。

---

## 4. 复验闭环状态

- 上一轮缺陷 5 条（`qa/defects.md`）：BUG-01/02/03/04 已复验通过；**BUG-05 未在正本修复**（= 本报告 MF-01）。
- 本报告新增的 MF-02/03/04/05/06 为**文档-实现一致性**问题，属本轮评审新发现，**尚未复验**（需对应所有者修改后再次核对正本哈希与文本）。

---

## 5. 结论

- **不予签发**：存在 1 条 High（MF-01，面向用户正本仍含与实现矛盾的并发描述）+ 5 条 Medium/Low 必改项。
- 修复顺序建议：先由 **release** 采纳 dev v1.1 内容替换 `USER_GUIDE.md` 正本（MF-01/02/03 一并解决），再由 **lead** 更新 `design.md` 登记 BUG-01/03 修复带来的模型与规则变更（MF-04/05/06）。
- 全部必改项修复后，须对 release 与 lead 正本**重新计算哈希并复验文本**，方可判定闭环。

---

## 6. 工具受限说明

- 本轮使用 `shared_read`（list + read，共 3 轮）读取全部正本，无工具失败。
- 未使用 `browser_check`/`python_interpreter`：本任务为文档-实现一致性评审，结论基于正本正文比对，未做运行时复跑（运行时验证由 `qa/reverify_report.md` 承担，本报告已引用其证据）。
- 未获得 `develop`/`docs` 工作区（不存在），已按实际工作区 `dev`/`lead`/`release` 评审并显式说明。
