# 测试执行证据 — 仪表盘聚合模块

## 1. 单元测试

命令：

```bash
python -m unittest tests.test_aggregation -v
```

结果：`Ran 20 tests ... OK`（RC=0）

- 本模块用例：`tests/test_aggregation.py` 共 **20** 个（TestMetrics 15 + TestApiLayer 5）。
- 全量 discover（含既有 `tests/test_api.py` 9 个回归用例）合计 29 个，全部通过。

### 断言计数口径（可复算）

- 本模块 20 个用例，每个用例含 1–6 条 `assert*`，合计 **48** 条断言。
- 通过/失败：48 通过 / 0 失败（首轮 1 失败见 §3，修正测试期望后复跑全绿）。

### 覆盖矩阵（对照 §3 指标 / §4 契约）

| 用例 | 覆盖点 |
|---|---|
| test_totals_and_cancel_rate | M7/M8 取消频率与取消率（1/4=25.0） |
| test_range_days | M1 区间天数 |
| test_per_room_frequency_and_duration | M2/M3 频率与时长 |
| test_utilization | M4 利用率（8.3 / 4.2） |
| test_usage_level_thresholds | M9/M10 阈值判定 |
| test_busiest_date_tie_earliest | M5 并列取最早 |
| test_busiest_slot | M6 时段展开 + 并列取最早 slot |
| test_room_filter | room_id 过滤 |
| test_room_not_found | 404 契约 |
| test_from_after_to | 400 契约 |
| test_bad_date | 400 日期格式契约 |
| test_empty_range | 空集：0/null + note |
| test_recommendations_low_utilization | M11 低使用/容量充足建议 |
| test_high_usage_recommendation | M11 高使用建议（100%） |
| test_high_cancellation_recommendation | M11 高取消率建议（66.7%） |
| test_default_range_30_days | D1 缺省 30 天窗口 |
| test_explicit_params | 显式参数 + room_id 字符串 |
| test_room_id_non_integer | BUG-04 严格整数契约 |
| test_parse_room_id_bool_rejected | bool 拒绝 |
| test_parse_room_id_none | None/空 → None |

## 2. 真实数据库集成验证

对 dev 工作区正本 `booking.db`（导入副本，SHA-256 见交接校验）执行：

- 读取 rooms（5 间）、bookings（3 条：2 active + 1 cancelled），日期范围 2026-12-16~2026-12-19。
- `get_dashboard(conn, "2026-12-16", "2026-12-19")` 返回：
  - totals: active=2, cancelled=1, total=3, minutes=120, hours=2.0, cancel_rate=33.3
  - busiest_date: 2026-12-16 (1)
  - busiest_slot: 周三 09:00-09:30 (1)
  - 5 个房间均列出，利用率 2.1/2.1/0/0/0
- `dashboard_api(conn, {})` 缺省范围返回 200，range = 今天-29 ~ 今天（30 天）。

结论：模块与现有 schema（字段名、status 取值、分钟数语义）**真实兼容**，非等价复算。

## 3. 首轮失败与修正（诚实记录）

- 首轮 `test_empty_range` 失败：期望 `low_usage_rooms == []`，实际返回 2 个 0% 房间。
- 判定：**代码符合 §3 M10 字面口径**（`utilization ≤ 20%` 含 0.0%），是**测试期望写错**。
- 修正：改测试期望为「低使用列表含全部 0% 房间」，复跑全绿。
- 未改动实现逻辑（避免为迁就错误期望而偏离规格）。

## 4. 工具受限说明

- 使用 `python_interpreter` 真实执行 unittest 与集成脚本，无失败。
- 未使用 `browser_check`：本任务为后端聚合 API，无前端页面交付（前端属另一任务）。
- 未在线验证：无外部依赖，全部本地标准库执行。
