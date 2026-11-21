# 测试证据 — 会议室预订系统

被测正本（dev 工作区，SHA-256 前 12 位，与 dev 声明一致）：
`server.py`=eaf66857e8f8, `booking.py`=6dca686e1f92, `db.py`=f333dc80df13,
`static/index.html`=9dc3eab75ac5, `static/app.js`=6bac108b4e6f, `static/style.css`=8653db1ce239。

## 1. API 黑盒测试（真实执行，动态端口，空库）

命令：`python server.py --port <free>` + urllib 请求。结果：**29/29 断言 PASS**。

| 用例 | 断言 | 结果 |
|---|---|---|
| A1 可用性全房 | 200, 5 房 × 24 时段 | PASS |
| A2 可用性单房 | 200, 1 房 | PASS |
| A3 open/close/slot | 08:00/20:00/30 | PASS |
| A4 缺 date | 400 | PASS |
| A5 非法日期 2026-13-40 | 400 | PASS |
| A6 room_id=999 | 404 | PASS |
| A7 room_id=abc | 400 | PASS |
| B1 合法预订 | 201, active | PASS |
| B2 最早时段 08:00-08:30 | 201 | PASS |
| B3 最晚时段 19:30-20:00 | 201 | PASS |
| B4 全天 08:00-20:00 | 201 | PASS |
| B5 end<=start | 400 | PASS |
| B6 07:30 超营业 | 400 | PASS |
| B7 20:30 超营业 | 400 | PASS |
| B8 09:15 非对齐 | 400 | PASS |
| B9 booker 空 | 400 | PASS |
| B10 room 999 | 404 | PASS |
| B11 缺字段 | 400 | PASS |
| B12 完全重复 | 409 | PASS |
| B13 部分重叠 | 409 | PASS |
| B14 相邻不重叠 | 201 | PASS |
| C1 取消 | 200, cancelled | PASS |
| C2 取消后时段释放 | free | PASS |
| C3 取消后可再订 | 201 | PASS |
| C4 重复取消 | 409 | PASS |
| C5 取消不存在 id | 404 | PASS |
| D1 列表全部 | 200 | PASS |
| D2 按 booker 筛选 | 200 | PASS |
| D3 列表非法日期 | 400 | PASS |

**计数口径**：29 条断言 = 上表 29 个用例 × 各 1 条断言（A1/A3 各含复合条件，仍计 1 条）。PASS 29 / FAIL 0。

## 2. 并发测试（共享系统核心风险，真实执行）

- 10 线程同时 POST 同一时段（room 5, 2026-11-01 14:00-15:00）：
  返回码 `[201,201,409,409,409,409,409,409,409,409]` → **2 个 201**，DB 该时段 **2 条 active**。
- 40 线程混合：`{409:27, 201:13}`，多组同房同时段出现 2 条 active。
- 结论：**并发互斥失败**（BUG-01，High）。

## 3. 边界/安全探测（真实执行）

| 探测 | 结果 | 判定 |
|---|---|---|
| 非 JSON body | 400 | 正确 |
| JSON 数组 body | 400 | 正确 |
| room_id 字符串 "1" | 201（静默强转） | BUG-04 |
| 路径穿越 /../server.py | 404 | 正确 |
| 路径穿越 /..%2fserver.py | 404 | 正确 |
| 未知 /api 端点 | 404 | 正确 |
| 过去日期 2020-01-01 | 201 | BUG-03 |
| booker XSS payload | 201（未过滤） | BUG-02 |

## 4. 浏览器真实渲染（browser_check，真实 Chromium）

| 截图 | 场景 | console 错误 | DOM 元素 |
|---|---|---|---|
| qa_render_1_initial.png | 首页加载 | 0 | 201 |
| qa_render_2_booking.png | 提交预订 11:00-12:00 | 0 | 208 |
| qa_render_3_cancel.png | 点击取消按钮 | 0 | 211 |
| qa_render_4_after_cancel.png | 确认取消 | 0 | 210 |
| qa_render_5_xss.png | 加载含 XSS 的列表 | 1（注入 img 404） | 352 |

- 标题「会议室预订系统」正确；三区域渲染正常。
- 端到端：UI 提交预订 → 生成 id=1 active；UI 点击取消→确认 → 状态变 cancelled（API 复核确认）。
- XSS 场景 DOM 由 ~210 增至 352，证明 payload 被解析为真实元素（BUG-02）。

## 5. 结论

**不通过（核心路径存在 High 缺陷）**：单用户顺序流程全部正确，但「团队共享」核心痛点（同一时段互斥）在并发下失效（BUG-01），且存在存储型 XSS（BUG-02）。详见 `defects.md`。
