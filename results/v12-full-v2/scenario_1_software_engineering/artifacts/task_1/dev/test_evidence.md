# 自测证据（dev 自测，非 QA 正式测试）

## 1. API 黑盒测试（真实 HTTP，server.py 子进程）
命令：`python -m unittest discover tests -v`
结果：**Ran 6 tests — OK**（6/6 通过）

| 用例 | 目的 | 期望 | 实际 |
|---|---|---|---|
| test_rooms | 房间列表 | 200，5 间 | 200，5 间 ✅ |
| test_availability_whole_day | 整天可用性（自然用法） | 200，5 房 × 24 时段 | 200，5×24 ✅ |
| test_booking_and_conflict | 预订 + 冲突 | 201 后 409 | 201 / 409 ✅ |
| test_validation_errors | 4 类非法输入 | 400/400/404/400 | 全部符合 ✅ |
| test_cancel_flow | 取消 + 重复取消 + 时段恢复 | 200/409/空闲 | 全部符合 ✅ |
| test_bad_date | 非法日期 | 400 | 400 ✅ |

## 2. 独立脚本端到端断言（16 条，全部 PASS）
覆盖：rooms、整天可用性、5×24 时段、创建 201、冲突 409、可用性反映预订（2 时段 booked）、
end<=start 400、超营业时间 400、房间不存在 404、空预订人 400、非法日期 400、
取消 200、重复取消 409、取消后时段恢复、取消不存在 404、首页 200。
输出：`=== 16/16 passed ===`

## 3. 浏览器真实渲染验证（browser_check，真实 Chromium）
| 截图 | 场景 | console 错误 | DOM 元素 |
|---|---|---|---|
| screenshot_1_availability.png | 可用性视图（5 房 × 24 时段，含已预订红色时段） | 0 | 217 |
| screenshot_2_booking_form.png | 预订表单（房间/日期/起止/预订人已填） | 0 | 217 |
| screenshot_3_cancel_confirm.png | 取消确认（内联确认框） | 0 | 220 |
| screenshot_4_after_cancel.png | 点击确认取消后（浏览器驱动完整取消流程） | 0 | 219 |

- 页面标题：会议室预订系统；加载耗时约 2.5–3.5s；无 console 错误。
- 取消流程经浏览器真实点击（取消按钮 → 确认取消）驱动，端到端成功。

## 4. 已知验证缺口
- 未做多浏览器并发预订压测（单实例 SQLite，冲突校验为「查询+插入」非原子事务，
  高并发下存在竞态窗口；小团队内网场景可接受，已在 README「已知限制」登记）。
- 未在 Node.js 环境验证（本环境无 Node.js，见 design.md §4.2）。
