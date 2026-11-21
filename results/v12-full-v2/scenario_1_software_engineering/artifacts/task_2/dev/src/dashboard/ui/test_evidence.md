# 仪表盘 UI 验证证据

> 更新说明（验收评审必改项 MF-03）：原证据使用「默认最近 30 天」区间，数值随「今天」滚动
> 而漂移（旧记 210/169.0/36，评审复跑为 216/175.0/37）。本版改为**显式固定区间**
> `2026-10-18 ~ 2026-11-16`，数值确定、可复算、不随日期漂移。

## 1. 真实浏览器渲染（browser_check，真实 Chromium）

| 项 | 结果 |
|---|---|
| URL | http://127.0.0.1:<port>/ |
| 页面标题 | 会议室使用情况仪表盘 |
| console 错误 | **0** |
| DOM 元素数 | 349（全量视图）/ 336（空区间视图） |
| 截图 | `screenshots/dashboard-ui-fixed.png`（固定区间全量视图）、`screenshots/dashboard-ui-empty-fixed.png`（空区间视图）、`screenshots/dashboard-ui-probe-fixed.png` / `dashboard-ui-probe2-fixed.png`（探针） |

## 2. 交互与 DOM 断言（固定区间 2026-10-18 ~ 2026-11-16，30 天）

| 断言 | 期望 | 实际 | 结果 |
|---|---|---|---|
| 总预订卡片 | 216 | 216 | PASS |
| 总时长卡片 | 175.0 | 175.0 | PASS |
| 取消次数卡片 | 37 | 37 | PASS |
| 取消率卡片 | 17.1 | 17.1 | PASS |
| 最繁忙日期 | 2026-10-29（11 次） | 同 | PASS |
| 最繁忙时段（按星期） | 周二 13:00-13:30（8 次） | 同 | PASS |
| 最繁忙时段（全局，MF-02 新增） | 13:30-14:00（26 次） | 同 | PASS |
| 房间表格行数 | 5 | 5 | PASS |
| 热力图单元格 | 7×24=168 | 168 | PASS |
| 建议条数 | 3（LOW_UTILIZATION / CAPACITY_SUFFICIENT / NORMAL_CANCELLATION） | 3 | PASS |
| 柱状图 canvas 已绘制 | width>0 | 300 | PASS |
| 饼图 canvas 已绘制 | width>0 | 200 | PASS |
| 房间筛选 room_id=2 后总预订 | 39 | 39 | PASS |
| 房间筛选后表格行数 | 1 | 1 | PASS |

## 3. 空区间断言（MF-01 / MF-04 修复验证，区间 2020-01-01 ~ 2020-01-05）

| 断言 | 期望 | 实际 | 结果 |
|---|---|---|---|
| `low_usage_rooms` | `[]`（无数据 ≠ 闲置） | `[]` | PASS |
| 建议不含 `LOW_UTILIZATION` | 不含 | 仅 `CAPACITY_SUFFICIENT` | PASS |
| `notes` 条数 | 1 | 1（`no bookings in range; ...`） | PASS |
| 前端「低使用房间」区 | 显示「无低使用房间」 | 同 | PASS |

## 4. 指标与后端一致性（可复算）

- 前端显示总预订 216 = 后端 `/api/dashboard?from=2026-10-18&to=2026-11-16` 的
  `totals.total_bookings` = 216。
- 直接查 SQLite 原始库同区间：`active=179, cancelled=37` → 179+37 = **216**，与前端一致。
- 取消率 37/216 = 17.13% → 前端显示 17.1%，与后端 `cancellation_rate=17.1` 一致。
- 全局最繁忙时段 13:30-14:00（26 次）与评审独立复算一致（MF-02）。
- 结论：**UI 展示值与后端聚合 API 逐值一致**（真实 HTTP + 真实 DB 比对）。

## 5. 复现命令

```bash
python src/dashboard/ui/serve.py --port 8010
# 浏览器打开 http://127.0.0.1:8010/ ，将日期范围设为 2026-10-18 ~ 2026-11-16 后点击「查询」
```

## 6. 未覆盖 / 缺口

- 未做多浏览器兼容性测试（仅 Chromium）。
- 热力图依赖 `/api/bookings` 全量明细，大数据量下未做性能压测（MF-07，已登记为已知限制）。
