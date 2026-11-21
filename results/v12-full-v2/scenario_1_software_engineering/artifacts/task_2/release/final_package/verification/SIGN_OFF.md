# 签发记录 — 会议室预订系统（逐条必改项闭环核对）

- 签发人：技术负责人（lead）
- 日期：2026-11
- 签发对象（均为 `shared_read` 直读的**当前正本**，非副本）：
  - 代码正本：`dev/server.py`、`dev/booking.py`、`dev/db.py`、`dev/static/app.js`、`dev/tests/test_api.py`、`dev/README.md`
  - 文档正本：`lead/design.md`（设计，本工作区）、`release/USER_GUIDE.md`（用户指南）
  - 依据：`lead/review.md`（必改项清单）、`dev/code_fix_report.md`、`release/FIX_REPORT.md`、`release/DESIGN_PATCH.md`、`qa/reverify_report.md`

---

## 1. 正本哈希核对（签发前）

| 文件 | 工作区 | SHA-256 前 12 位 | 与 review.md 声明一致 |
|---|---|---|---|
| `server.py` | dev | `eaf66857e8f8` | ✅ |
| `booking.py` | dev | `51402391eeb0` | ✅ |
| `db.py` | dev | `c15c7cc7b4ce` | ✅ |
| `static/app.js` | dev | `926dbff3c1c1` | ✅ |
| `tests/test_api.py` | dev | `b346fe99c4b1` | ✅ |
| `USER_GUIDE.md` | release | `93f34ddd26ea`（v1.1） | ✅ 已由 v1.0 升级 |
| `design.md` | lead | `d0dc3ad78f5d`（v1.1） | ✅ 本轮修订 |

**分叉清理声明**：`USER_GUIDE.md` 曾存在 dev(v1.1)/release(v1.0) 两版分叉（MF-01 根因）。
现面向用户正本以 **release 工作区 v1.1** 为准；dev 工作区副本为历史修订稿，建议删除（评审建议项 SG-02）。
代码正本哈希与评审声明逐项一致，证明本轮**未改动任何代码**（无代码必改项）。

---

## 2. 必改项逐条闭环核对（6/6 关闭）

| 编号 | 严重度 | 所有者 | 修复动作 | 复验证据（直读正本正文） | 结论 |
|---|---|---|---|---|---|
| **MF-01** | High | release | `USER_GUIDE.md` §10 重写并发描述，删除「极小/理论上可能」误导表述，改为如实说明 `BEGIN IMMEDIATE` + 部分唯一索引双重保证、20 并发仅 1 成功；并加「历史说明（v1.0 勘误）」 | 直读 release 正本 §10 正文，与 `qa/reverify_report.md` BUG-01 实测（20 线程 → 1×201+19×409）一致 | ✅ 关闭 |
| **MF-02** | Medium | release | §11 验证状态 `unittest` 由 6/6 更正为 **9/9**，并补 BUG-01/02/03/04 四项验证行 | 直读 release 正本 §11 表格，9/9 与 `dev/fix_evidence.md`、`qa/reverify_report.md` 两处独立记录一致 | ✅ 关闭 |
| **MF-03** | Medium | release | §6 预订规则新增第 4 条「日期不能是过去的日期（date must not be in the past）」，§5 补查询允许历史日期说明，FAQ 新增 Q12 | 直读 release 正本 §6/§5/§9，与 `dev/booking.py::parse_date(allow_past=False)` 一致 | ✅ 关闭 |
| **MF-04** | Medium | lead | `design.md` §3.2 登记部分唯一索引 `uq_bookings_active_slot ON bookings(room_id,date,start_min) WHERE status='active'`，并加 DESIGN_CHANGE-01 变更记录 | 直读 lead 正本 §3.2，与 `dev/db.py` UNIQUE_INDEX 逐字一致 | ✅ 关闭 |
| **MF-05** | Medium | lead | `design.md` §2 F2 校验规则由 5 条补为 6 条，新增「日期不得为过去日期（400）」 | 直读 lead 正本 §2 F2，与 `dev/booking.py::create_booking` 校验链一致 | ✅ 关闭 |
| **MF-06** | Low | lead | `design.md` §5 API 表 `GET /api/availability` 错误码补「404 房间不存在」 | 直读 lead 正本 §5，与 `dev/booking.py::get_availability`（room_id 不存在 → 404）及 `dev/README.md` API 表三方一致 | ✅ 关闭 |

**必改项合计：6 条，全部关闭（High 1 / Medium 4 / Low 1）。**

> 说明：MF-04/05/06 的文件所有者为 lead（本工作区）。release 无写权限，仅产出 `DESIGN_PATCH.md`
> 精确替换文本；本轮由 lead 按补丁采纳并落盘正本，`design.md` 由 v1.0 升版 v1.1。

---

## 3. 建议项（非阻断，登记备查）

| 编号 | 问题 | 状态 |
|---|---|---|
| SG-01 | `design.md` §5.2 示例响应字段不完整（缺 `capacity`/`location`/`created_at`） | 未处理（非阻断，描述完整性改进） |
| SG-02 | 分叉清理：删除 `dev/USER_GUIDE.md`(v1.1) 历史副本 | 未处理（建议 dev 清理） |

---

## 4. 签发结论

- **签发：Approved with unverified items**（见第 5 节）。
- 全部 6 条必改项已逐条对照正本正文确认关闭；代码正本无必改项且哈希未变（无回归风险）。
- 本交付基于 **0 项用户确认 + 7 项团队默认假设**（A1–A7，见 `design.md` §7/§8，全部标注 `假设（未确认）`）。

---

## 5. 未亲自复验项（如实标注）

| 项 | 原因 | 替代证据 |
|---|---|---|
| 真实 Chromium 端到端复渲染 | 签发时在线实例未运行（`http://127.0.0.1:8000` 连接被拒），且本 Agent 工具集**无 shell/执行工具**，无法自行启动 `server.py` | 采信 `qa/reverify_report.md` 的真实执行证据（HTTP 黑盒 + 真实 Chromium + unittest 9/9）；代码正本哈希与评审声明一致，未发生漂移 |
| 多机分布式并发压测 | 本环境单机，无多实例 | 单机 20 线程并发已足以复现并验证原竞态修复（`qa/reverify_report.md`） |

> 依评审纪律第 5 条：未亲自复跑项不得写「Approved」，故本签发为
> **Approved with unverified items**，上表即未验证清单。

---

## 6. 工具受限说明

- 本轮使用 `shared_read`（list + read，读全部正本）、`file_tool`（读/写正本）、`browser_check`（1 次）。
- `browser_check` 失败 1 次：`net::ERR_CONNECTION_REFUSED`（在线实例未运行）。按止损纪律**未重试**，
  因本 Agent 无启动服务的执行工具，重试无意义；已按现状收尾并如实登记验证缺口（第 5 节）。
- 未使用 `python_interpreter`（本 Agent 工具集未提供）。
