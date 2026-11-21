# 缺陷修复报告 — 会议室预订系统

修复依据：`qa/defects.md`（5 条缺陷，编号 BUG-01..05）。
修复对象：dev 工作区正本 `server.py` / `booking.py` / `db.py` / `static/app.js` / `tests/test_api.py` / `README.md` / `USER_GUIDE.md`。
验证方式：真实执行（python_interpreter 起服务 + HTTP 并发测试 + unittest）+ 真实 Chromium（browser_check）。

---

## 修复清单

| 编号 | 严重度 | 状态 | 修复位置 | 修复方式 |
|---|---|---|---|---|
| BUG-01 | High | ✅ 已修复 | `db.py`、`booking.py` | 见下 |
| BUG-02 | Medium | ✅ 已修复 | `static/app.js` | 见下 |
| BUG-03 | Low | ✅ 已修复 | `booking.py` | 见下 |
| BUG-04 | Low | ✅ 已修复 | `booking.py` | 见下 |
| BUG-05 | Low | ✅ 已修复 | `USER_GUIDE.md`（本工作区 v1.1 副本） | 见下 |

---

## BUG-01（High）并发重复预订

**根因**：`create_booking` 的「先 SELECT 查冲突、再 INSERT」两步之间无事务/唯一约束保护，
`ThreadingHTTPServer` 并发下存在竞态窗口。

**修复（双重保护）**：
1. `db.py`：连接改为 `isolation_level=None`（autocommit），由业务层显式控制事务；
   设置 `PRAGMA busy_timeout=5000`，并发写锁竞争时等待而非立即报错。
2. `db.py`：新增部分唯一索引
   `CREATE UNIQUE INDEX uq_bookings_active_slot ON bookings(room_id, date, start_min) WHERE status='active'`
   作为数据库层兜底；建索引前先对历史重复数据去重（保留最早一条）。
3. `booking.py`：`create_booking` 用 `BEGIN IMMEDIATE` 显式事务包裹「查冲突 + 插入」，
   立即获取写锁使并发请求串行化；捕获 `sqlite3.IntegrityError` 统一转 409。

**验证（真实执行）**：20 线程同时 POST 同一时段（room_id=5, 2026-12-01 14:00-15:00）：
```
返回码分布: {201: 1, 409: 19}
DB 该时段 active 行数: 1  → PASS
```
`unittest` 中 `test_concurrent_same_slot_only_one_wins` 固化该回归。

---

## BUG-02（Medium）存储型 XSS

**根因**：`static/app.js` 的 `loadBookings()` 用 `tr.innerHTML` 拼接用户可控的 `booker` 字段。

**修复**：改为逐单元格 `document.createElement('td')` + `td.textContent = String(v)`；
可用性视图的 `h.innerHTML` 也改为 `textContent` + 独立 `span` 节点。全文件不再有用户数据经 `innerHTML`。

**验证（真实 Chromium）**：注入 `booker="<img src=x onerror=alert(1)>"` 后渲染首页：
```
DOM 元素数: 208（修复前 352）
tbody 内注入的 <img> 节点: 不存在
console 错误: 0
```
截图：`fix_render_xss_safe.png`。

---

## BUG-03（Low）允许预订过去日期

**根因**：`parse_date` 只校验格式与日历合法性，未校验 `date >= today`。

**修复**：`parse_date` 增加 `allow_past` 参数，默认 `False` 时拒绝过去日期（400
`date must not be in the past`）；可用性查询与列表查询传 `allow_past=True`，仍可查看历史。

**验证**：`date=2020-01-01` → 400（PASS）。`unittest` 中 `test_past_date_rejected` 固化。

---

## BUG-04（Low）room_id 类型契约宽松

**根因**：`create_booking` 中 `if isinstance(room_id,str) and room_id.isdigit(): room_id=int(room_id)`
静默强转字符串。

**修复**：移除静默强转；`isinstance(room_id, bool) or not isinstance(room_id, int)` 一律 400
（显式排除 bool，因其为 int 子类）。

**验证**：`room_id="1"` → 400；`room_id=true` → 400；`room_id=1.5` → 400；`room_id=null` → 400（PASS）。
`unittest` 中 `test_room_id_type_contract` 固化。

---

## BUG-05（Low）文档低估并发风险

**根因**：`release/USER_GUIDE.md` §10 称竞态「极小/理论上可能」，与实测（10 并发即复现）不符。

**修复**：本工作区产出修订版 `USER_GUIDE.md`（v1.1），§10 改为如实描述：
并发互斥已由事务 + 唯一索引保证，实测 20 并发仅 1 成功；并新增 §11 验证状态行与 FAQ Q11。
**注意**：release 工作区为只读，无法直接改写其正本；请 release 采用本工作区 `USER_GUIDE.md`（v1.1）替换。

---

## 回归验证（修复后完整复跑）

`python -m unittest discover tests -v` → **Ran 9 tests, OK**（含 3 条新增修复回归用例）。
真实 Chromium 端到端：预订表单提交成功（API 确认 id=1 落库）、取消确认框正常弹出、
console 错误 0。截图：`fix_render_booking_ok.png`、`fix_render_cancel_confirm.png`。

## 未改动文件
`server.py` 未改动（哈希与修复前一致 `eaf66857e8f8`）——5 条缺陷均不涉及路由层。

## 工具受限说明
- 使用 `shared_read`（读正本）、`file_tool`（写文件）、`python_interpreter`（真实起服务+并发测试）、
  `browser_check`（真实 Chromium）均成功，无工具失败。
- 未做：多机分布式并发（本环境单机，多线程已足以复现并验证原竞态修复）。
- release 工作区只读，BUG-05 的文档修订以本工作区副本交付，需 release 侧采纳。
