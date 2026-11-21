# 缺陷列表 — 会议室预订系统

被测正本：dev 工作区 `server.py`(eaf66857e8f8) / `booking.py`(6dca686e1f92) / `db.py`(f333dc80df13) / `static/*`。
测试方式：API 级黑盒（HTTP）+ 真实 Chromium（browser_check）。所有缺陷均真实复现。

---

## BUG-01 ｜ 严重度：High ｜ 并发重复预订（同一时段被两人同时订走）

**复现步骤**
1. 启动 `python server.py --port 8123`（空库）。
2. 用 10 个线程同时 POST `/api/bookings`，body 完全相同：
   `{"room_id":5,"date":"2026-11-01","start":"14:00","end":"15:00","booker":"uN"}`
3. 观察返回码，并 GET `/api/bookings?date=2026-11-01` 统计 active 行数。

**预期**：仅 1 个请求返回 201，其余 9 个返回 409（同一时段互斥）。
**实际**：`[201, 201, 409, 409, 409, 409, 409, 409, 409, 409]` → **2 个 201**，数据库该时段存在 **2 条 active 记录**（双重预订）。
40 并发混合场景同样复现：`{409: 27, 201: 13}`，其中多组同房同时段出现 2 条 active。

**根因**：`booking.create_booking` 的冲突校验是「先 SELECT 查冲突、再 INSERT」，两步之间无事务/唯一约束保护（`db.py` 的 `bookings` 表无 `UNIQUE(room_id,date,start_min)` 或排他约束），`ThreadingHTTPServer` 并发处理时存在竞态窗口。

**影响**：这是「团队共享会议室」的核心痛点——两人同时抢同一时段会双双预订成功，系统失去互斥保证。

---

## BUG-02 ｜ 严重度：Medium ｜ 存储型 XSS（预订人字段未转义）

**复现步骤**
1. POST `/api/bookings`，`booker` 填 `<img src=x onerror=alert(1)>`（返回 201，服务端未过滤）。
2. 浏览器打开首页，预订列表加载该记录。

**预期**：预订人名字以纯文本显示（如 `&lt;img...&gt;`），不执行脚本。
**实际**：`static/app.js` 的 `loadBookings()` 用 `tr.innerHTML = ...${b.booker}...` 拼接，payload 被当作 HTML 解析——真实 Chromium 中 DOM 元素数由 ~210 骤增至 **352**，并产生 console 错误 `Failed to load resource: 404 (Not Found)`（浏览器尝试加载注入的 `<img src=x>`），`onerror` 脚本被触发。

**根因**：前端用 `innerHTML` 渲染用户可控的 `booker` 字段，未做 HTML 转义（对比：可用性视图用 `textContent`，是安全的）。

**影响**：任何能提交预订的人可对查看列表的所有人注入脚本（内网小团队场景下仍属真实风险）。

---

## BUG-03 ｜ 严重度：Low ｜ 允许预订过去日期

**复现步骤**：POST `/api/bookings`，`date` 填 `2020-01-01`，其余合法。
**预期**：拒绝（400），或至少给出明确提示。
**实际**：返回 **201**，成功创建一条 2020 年的 active 预订。
**根因**：`booking.parse_date` 只校验格式与日历合法性，未校验 `date >= today`。
**影响**：可产生无意义的过期预订，污染列表与可用性视图。

---

## BUG-04 ｜ 严重度：Low ｜ `room_id` 类型契约宽松（字符串被静默接受）

**复现步骤**：POST `/api/bookings`，`room_id` 传字符串 `"1"`（非整数）。
**预期**：按契约（`room_id must be an integer`）返回 400。
**实际**：返回 **201**，`booking.create_booking` 中 `if isinstance(room_id,str) and room_id.isdigit(): room_id=int(room_id)` 静默强转。
**影响**：契约不一致，客户端可能依赖非文档化行为；属健壮性/一致性问题，非阻断。

---

## BUG-05 ｜ 严重度：Low ｜ 文档低估并发缺陷严重度（文档-实现一致性）

**位置**：`release/USER_GUIDE.md` §10 已知限制。
**问题**：文档称竞态窗口「极小……理论上可能都成功，小团队日常使用无影响」。
**实际**：实测 10 并发即稳定复现 2 条 active（见 BUG-01），并非「极小/理论」，而是**易复现**。
**影响**：文档误导用户低估风险，与实现真实行为不符。

---

## 未发现缺陷的项（已通过）
- 可用性查询（整天/单房/边界/非法输入）全部符合契约。
- 预订校验 5 条规则（时间对齐、end>start、营业时间、booker 非空、房间存在）全部生效。
- 取消（软删除）、重复取消 409、取消后时段释放并可再订，全部正确。
- 路径穿越（`/../server.py`、`/..%2fserver.py`）被拦截返回 404。
- 前端正常流程渲染 0 console 错误，预订/取消端到端跑通。
