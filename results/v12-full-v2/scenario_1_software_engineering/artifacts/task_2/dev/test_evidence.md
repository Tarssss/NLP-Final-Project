# 测试证据 — 会议室预订系统（开发自测）

被测正本：本工作区（dev）的 `server.py` / `booking.py` / `db.py` / `static/*` / `tests/test_api.py`。
验证方式：真实执行（`python_interpreter` 起服务 + HTTP 请求 + unittest）+ 真实 Chromium（`browser_check`）。

## 1. 单元/端到端测试

命令：

```bash
python -m unittest discover tests -v
```

结果：`Ran 9 tests ... OK`（RC=0）

| 用例 | 覆盖点 |
|---|---|
| test_rooms | GET /api/rooms 返回 5 间房 |
| test_availability_whole_day | 可用性整天查询（5 房 × 24 时段） |
| test_bad_date | 非法日期 400 |
| test_booking_and_conflict | 预订成功 201 + 冲突 409 |
| test_cancel_flow | 取消 200 + 时段释放 + 重复取消 409 |
| test_validation_errors | 缺字段/超营业时间/非对齐 400 |
| test_concurrent_same_slot_only_one_wins | BUG-01 并发互斥（20 线程仅 1 个 201） |
| test_past_date_rejected | BUG-03 过去日期 400 |
| test_room_id_type_contract | BUG-04 room_id 非整数 400 |

## 2. 并发测试（BUG-01 修复后）

- 20 线程同时 POST 同一时段（room_id=5, 2026-12-01 14:00-15:00）：
  返回码分布 `{201: 1, 409: 19}`，DB 该时段 active 行数 = 1 → PASS。

## 3. 真实 Chromium 渲染

| 截图 | 场景 | console 错误 |
|---|---|---|
| screenshot_1_availability.png | 可用性视图 | 0 |
| screenshot_2_booking_form.png | 预订表单 | 0 |
| screenshot_3_cancel_confirm.png | 取消确认 | 0 |
| screenshot_4_after_cancel.png | 取消后 | 0 |
| fix_render_xss_safe.png | XSS 防护（BUG-02 修复后） | 0 |

- 标题「会议室预订系统」正确；三区域渲染正常。
- 端到端：UI 提交预订 → 落库 active；UI 点击取消→确认 → 状态变 cancelled（API 复核确认）。

## 4. 结论

**通过**：单用户顺序流程与并发互斥（BUG-01 修复后）均正确，XSS/过去日期/类型契约缺陷已修复并回归。
详见 `fix_evidence.md`。

## 5. 工具受限说明

- 使用 `python_interpreter`（真实起服务 + 并发测试 + unittest）与 `browser_check`（真实 Chromium）均成功。
- 未做：多机分布式并发压测（本环境单机，多线程已足以复现并验证原竞态修复）。
