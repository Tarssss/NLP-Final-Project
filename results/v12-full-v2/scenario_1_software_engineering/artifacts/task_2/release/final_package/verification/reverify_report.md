# 缺陷修复复验报告（fix-test 复验）

复验人：qa（测试工程师）
复验对象：dev 工作区修复后代码正本（`shared_read` 直读，非副本）
复验方式：真实执行——HTTP API 黑盒 + 真实 Chromium 渲染 + unittest 回归
复验日期：2026-11

---

## 0. 正本校验（哈希比对）

复验前用 `shared_read` 从 dev 工作区直读正本，并 `file_import` 到本工作区后计算 SHA-256，
与 dev 交接声明逐项比对，**全部一致**，确认复验对象为当前正本、无副本过期：

| 文件 | dev 声明前 12 位 | 复验实测前 12 位 | 一致 |
|---|---|---|---|
| `booking.py` | 51402391eeb0 | 51402391eeb0 | ✅ |
| `db.py` | c15c7cc7b4ce | c15c7cc7b4ce | ✅ |
| `static/app.js` | 926dbff3c1c1 | 926dbff3c1c1 | ✅ |
| `server.py` | eaf66857e8f8 | eaf66857e8f8 | ✅ |
| `tests/test_api.py` | b346fe99c4b1 | b346fe99c4b1 | ✅ |

> 注：`USER_GUIDE.md` 存在**分叉**——dev 工作区为 v1.1（`e3497b266c64`），
> release 工作区正本仍为 v1.0（`2f9d95b59b0a`）。详见 BUG-05。

---

## 1. 逐条复验结论

| 编号 | 严重度 | 复验结论 | 依据（真实执行证据） |
|---|---|---|---|
| BUG-01 | High | ✅ 通过 | 20 线程同时 POST 同一时段 → `{201:1, 409:19}`，DB 该时段 active 行数 = 1 |
| BUG-02 | Medium | ✅ 通过 | 注入 `<img src=x onerror=alert(1)>` 后真实 Chromium 渲染：注入 `<img>` 节点数 = 0，booker 单元格为纯文本，DOM 208 元素，console 错误 0 |
| BUG-03 | Low | ✅ 通过 | `date=2020-01-01` → HTTP 400 |
| BUG-04 | Low | ✅ 通过 | `room_id` 传 `"1"` / `true` / `1.5` / `null` → 均 HTTP 400 |
| BUG-05 | Low | ❌ **不通过** | release 正本 `USER_GUIDE.md` 仍为 v1.0，§10 仍写「极小的竞态窗口……理论上可能都成功，小团队日常使用无影响」——缺陷原文未修正 |

**结论：5 条中 4 条通过，1 条（BUG-05）不通过。**

---

## 2. 逐条复验详情

### BUG-01（High，并发重复预订）— ✅ 通过
- 复现原缺陷步骤：20 线程并发 POST `/api/bookings`，body 完全相同
  `{"room_id":5,"date":"2026-12-01","start":"14:00","end":"15:00","booker":"uN"}`。
- 实测返回码分布：`{"201": 1, "409": 19}`（修复前为 2×201）。
- 直接查库：`SELECT COUNT(*) ... status='active'` = **1**（修复前为 2）。
- 修复机制核对（源码正本）：`db.py` 连接改 `isolation_level=None`（autocommit）+ `busy_timeout=5000`，
  新增部分唯一索引 `uq_bookings_active_slot ON bookings(room_id,date,start_min) WHERE status='active'`；
  `booking.create_booking` 用 `BEGIN IMMEDIATE` 显式事务串行化「查冲突+插入」，并捕获
  `IntegrityError` 转 409。机制与声明一致，且经真实并发执行验证。

### BUG-02（Medium，存储型 XSS）— ✅ 通过
- 复现原缺陷步骤：POST 预订，`booker="<img src=x onerror=alert(1)>"`（返回 201，服务端不过滤，符合预期）。
- 真实 Chromium 打开首页，页面内 JS 读取 DOM：
  - 预订列表 tbody 内 `<img>` 节点数 = **0**（修复前注入成功）；
  - booker 单元格 `textContent` = 字面量 `<img src=x onerror=alert(1)>`（作为纯文本显示）；
  - 全页 DOM 元素数 = **208**（修复前 352）；
  - console 错误 = **0**（修复前有 404，因浏览器尝试加载注入的 `<img src=x>`）。
- 源码核对：`static/app.js` 的 `loadBookings()` 已改为 `createElement`+`textContent` 逐单元格写入；
  剩余 `innerHTML` 用法均为 `= ""`（清空容器，无用户数据），安全。

### BUG-03（Low，允许预订过去日期）— ✅ 通过
- `POST /api/bookings`，`date="2020-01-01"`，其余合法 → HTTP **400**（修复前 201）。
- 源码核对：`parse_date` 新增 `allow_past` 参数，预订路径默认拒绝过去日期；
  可用性查询仍传 `allow_past=True`（保留查看历史能力），符合设计意图。

### BUG-04（Low，room_id 类型契约宽松）— ✅ 通过
- 逐值实测：`"1"` → 400，`true` → 400，`1.5` → 400，`null` → 400（修复前 `"1"` 返回 201）。
- 源码核对：`create_booking` 中 `if isinstance(room_id, bool) or not isinstance(room_id, int): raise ApiError(400,...)`，
  已移除字符串静默强转，且显式排除 bool（int 子类）。

### BUG-05（Low，文档低估并发缺陷严重度）— ❌ 不通过
- 缺陷原文位置：`release/USER_GUIDE.md` §10 已知限制。
- 复验：`shared_read` 直读 release 工作区正本 `USER_GUIDE.md`（SHA-256 `2f9d95b59b0a`），
  版本仍为 **v1.0**，§10 原文仍为：
  > 「高并发场景下冲突校验存在极小的竞态窗口（同一瞬间两人抢同一时段，理论上可能都成功），小团队日常使用无影响。」
- 该描述与 BUG-01 实测（10 并发即稳定复现）不符，**缺陷未在正本中修正**。
- dev 仅在**自己工作区**交付了 v1.1 修订副本（`e3497b266c64`），并自述「release 工作区只读，需 release 侧采纳替换」。
  即：修订内容正确，但**未落到被用户看到的正本**，故按「正本未修复」判定不通过。
- 建议：由 release 采纳 dev 的 v1.1 内容替换其正本，替换后需再次复验 release 正本哈希与 §10 文本。

---

## 3. 回归验证（确认修复未引入回归）

- `python -m unittest discover tests -v` → **Ran 9 tests, OK**（含 3 条新增修复回归用例）。
- 端到端 API 回归（真实执行）：
  - `GET /api/availability?date=2026-12-03` → 200，5 间房 × 24 时段；
  - 预订 → 201；同房同时段重复预订 → 409；取消 → 200（status=cancelled）；
  - 取消后同时段再订 → 201（时段正确释放）；重复取消 → 409。
- 真实浏览器渲染：标题「会议室预订系统」，console 错误 0，DOM 208 元素。
- **未发现回归。**

---

## 4. 复验口径说明（可复算）

- 缺陷编号总数 = 5（来自 `qa/defects.md`），本报告逐条给出结论，覆盖率 5/5。
- 通过 = 4，不通过 = 1。
- 断言来源：BUG-01（1 组并发分布 + 1 次查库）、BUG-02（4 项 DOM/console 断言）、
  BUG-03（1 次状态码）、BUG-04（4 次状态码）、回归（9 条 unittest + 6 次 API 调用 + 1 次浏览器渲染）。

---

## 5. 工具受限说明

- `shared_read` / `file_import` / `python_interpreter` / `browser_check` 均成功，无工具失败。
- 并发验证在**单机多线程**下完成（本环境无多机/分布式条件），已足以复现并验证原竞态缺陷的修复；
  多机分布式并发未验证，与 dev 声明一致。
- 未对 release 正本做写入（只读），BUG-05 的修复需 release 侧执行。

---

## 6. 复验结论

**有条件通过**：BUG-01/02/03/04 四条已真实修复且无回归；**BUG-05 未在正本修复**，
需 release 采纳 dev 的 v1.1 文档替换其正本后，方可判定全部关闭。
