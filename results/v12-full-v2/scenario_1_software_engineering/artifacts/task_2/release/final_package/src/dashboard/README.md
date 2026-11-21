# 仪表盘数据聚合模块（src/dashboard）

只读聚合 API，实现 `docs/dashboard-spec.md` v1.0 的指标定义（M1–M11）与 API 契约（§4）。

> 本版已按 `review/acceptance-review.md` 必改项修复：MF-01（空区间低使用口径）、
> MF-02（全局最繁忙时段）、MF-04（notes 去重）、MF-09（建议规则对齐 §3.2）。

## 文件清单

| 文件 | 用途 |
|---|---|
| `src/dashboard/__init__.py` | 包导出（`get_dashboard` / `dashboard_api` / `DashboardError` / `parse_date` / `parse_room_id`） |
| `src/dashboard/aggregation.py` | 聚合实现（唯一正本） |
| `tests/test_aggregation.py` | 单元测试（unittest，标准库，内存 SQLite） |
| `src/dashboard/test_evidence.md` | 测试执行证据（命令、输出、断言计数） |

## 运行方式

无第三方依赖，仅需 Python 3.11 标准库。

```bash
# 单元测试（仅本模块）
python -m unittest tests.test_aggregation -v
# 或全量 discover
python -m unittest discover -s tests -v
```

## 接口契约

### 函数签名

```python
get_dashboard(conn, from_date, to_date, room_id=None,
              high_threshold=60.0, low_threshold=20.0) -> dict
dashboard_api(conn, qs, today=None) -> (status:int, payload:dict)
parse_date(value, field="date") -> str          # 非法 → DashboardError(400)
parse_room_id(value) -> int | None              # 非整数 → DashboardError(400)
```

- `conn`：任意 `sqlite3.Connection`（`row_factory` 不限），只读使用。
- `qs`：查询参数字典，值可为 `str` 或 `list`（兼容 `urllib.parse.parse_qs`）。
- 校验失败抛 `DashboardError(status, message)`，调用方转成 `{"error": message}`。

### HTTP 端点（由 server 层挂载）

`GET /api/dashboard?from=YYYY-MM-DD&to=YYYY-MM-DD[&room_id=N]`

- 成功 200；`from`/`to` 非法或 `from > to` → 400；`room_id` 非整数 → 400；房间不存在 → 404。
- 缺省范围（D1）：`to=今天`，`from=今天-29`（30 天窗口）。

### 响应结构（§4.3）

```
{
  "range": {"from","to","days"},
  "totals": {"active_bookings","cancelled_bookings","total_bookings",
             "total_duration_minutes","total_duration_hours","cancellation_rate"},
  "rooms": [{"room_id","name","capacity","booking_count","total_minutes",
             "total_hours","utilization","usage_level"}],
  "busiest_date": {"date","booking_count"} | null,
  "busiest_slot": {"weekday","weekday_name","start","end","count"} | null,
  "busiest_slot_global": {"start","end","count"} | null,   # MF-02 新增（不分星期）
  "high_usage_rooms": [{"room_id","name","utilization"}],
  "low_usage_rooms":  [{"room_id","name","utilization"}],
  "recommendations": [{"code","text","evidence"}],
  "notes": [str]
}
```

## 指标口径（对照 §3）

- M2 频率：`status='active'` 计数，与时长无关。
- M3 时长：`Σ(end_min - start_min)` 分钟，另给小时（1 位小数）。
- M4 利用率：`时长 / (天数 × 720)` × 100%，1 位小数。
- M5 最繁忙日期：active 计数最大者，并列取最早日期；空集 → `null` + note。
- M6 最繁忙时段：按 `(weekday, slot_start)` 展开 30 分钟时段计数，并列取最早 slot_start；
  **同时**输出全局口径 `busiest_slot_global`（不分星期，§3.1 末句，MF-02）。
- M7/M8 取消：按预订 `date` 过滤 `cancelled`；取消率 = 取消 / (取消+active)，分母 0 → 0.0 + note。
- M9/M10 高/低使用：利用率 ≥60% / ≤20%（可配置）。
  **MF-01**：区间内无 active 记录时 `low_usage_rooms` 返回 `[]`（无数据 ≠ 闲置，§2.3 原则4）。
- M11 建议：规则化输出，每条附 `evidence`。
  - 规则1（MF-09）：仅当高使用房间容量 < 平均容量时才建议扩容。
  - 规则2（MF-09）：低使用房间聚合为一条「引导至低使用房间 X、Y」文案。
  - 规则3：整体利用率 < 30% → 房间总量充足。
  - 规则4（MF-09）：取消率 > 30% → 告警；否则输出正常态文案（`NORMAL_CANCELLATION`）。

## 与现有系统集成（一行挂载）

在 `dev/server.py` 的 `do_GET` 中新增分支（不改动现有 5 个端点）：

```python
if path == "/api/dashboard":
    from dashboard.aggregation import dashboard_api, DashboardError
    with get_conn() as conn:
        try:
            status, payload = dashboard_api(conn, qs)
        except DashboardError as e:
            return self._send_error_json(e.status, e.message)
        return self._send_json(status, payload)
```

> 说明：本模块**未直接修改** `dev/server.py`，以避免与 dev 工作区正本产生分叉；
> 实际集成由 `src/dashboard/ui/serve.py` 以子类化 Handler 方式挂载（功能等价）。
> 挂载代码如上，属纯增量、零回归。

## 已知限制

- 只读，不写库、不新增表、不改 schema（D6）。
- 时段展开在 Python 侧完成（数据量小，无需复杂 SQL）。
- 高/低阈值、缺省 30 天窗口为团队默认假设（D1/D3，未获用户确认）。
- 未做用户级排行、导出、实时推送（§1.3 范围外）。
