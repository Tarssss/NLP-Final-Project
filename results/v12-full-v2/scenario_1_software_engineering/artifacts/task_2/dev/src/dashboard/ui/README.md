# 会议室使用情况仪表盘 — 前端 UI

只读交互式仪表盘，实现 `docs/dashboard-spec.md` §5 UI 草图与 §4 API 契约。
纯原生 HTML/CSS/JS，无构建步骤、无外部依赖（与既有前端一致）。

## 文件

| 文件 | 用途 |
|---|---|
| `index.html` | 页面结构：筛选栏、概览卡片、柱状图、房间表格、最繁忙信息（按星期 + 全局）、热力图、取消率饼图、高/低使用摘要、建议区 |
| `style.css` | 样式（含热力图色阶、使用等级徽章） |
| `app.js` | 前端逻辑：`fetch('/api/dashboard')` 渲染全部指标；`fetch('/api/bookings')` 明细按 §3.1 规则展开为热力图 |
| `serve.py` | 启动脚本：在既有 `server.py` 之上挂载 `/api/dashboard` 并托管本目录静态页（纯增量，不改正本） |
| `demo.db` | 演示数据库（30 天随机种子数据，仅用于截图存证） |
| `server_run.log` / `server.pid` | 运行日志与进程号 |

## 运行方式

```bash
# 在 dev 工作区根目录执行
python src/dashboard/ui/serve.py --port 8010
# 浏览器打开 http://127.0.0.1:8010/
```

依赖：Python 3.11 标准库（`http.server` / `sqlite3`），无需 pip 安装。
可选环境变量 `DASHBOARD_DB` 指定 SQLite 文件（默认 `booking.db`）。

## 接口契约（与规格 §4 一致）

- `GET /api/dashboard?from=YYYY-MM-DD&to=YYYY-MM-DD[&room_id=N]` → 200 聚合 JSON；
  400 日期非法/区间倒置/room_id 非整数；404 房间不存在。错误体 `{"error": "..."}`。
- 前端消费字段：`range / totals / rooms / busiest_date / busiest_slot / busiest_slot_global /
  high_usage_rooms / low_usage_rooms / recommendations / notes`。
- 百分比为数值（不带 `%`），时长用 `_hours` 字段，空集返回 0/空数组。

## 交互

- 日期范围选择器（默认最近 30 天，按 UTC 计算避免时区跨日偏差）+ 房间下拉（全部/单房间）+ 查询按钮。
- 查询后：卡片、柱状图、表格、最繁忙信息、饼图、热力图、建议区同步刷新。
- 最繁忙时段同时展示「按星期」与「全局（不分星期）」两个口径（规格 §3.1）。
- 热力图：行=周一…周日，列=08:00–20:00（24 个 30 分钟时段），色深=预订数；
  单元格 `title` 提示「星期 时段 预订 N 次」。

## 安全约定

- **所有用户/后端数据一律用 `createElement` + `textContent` 渲染**，不使用 `innerHTML`
  拼接数据（与团队 BUG-02 修复约定一致，MF-06）。`innerHTML` 仅用于清空容器（`= ''`）。

## 已知限制

- 热力图数据来自 `/api/bookings` 明细（该端点无日期范围参数，前端在客户端按区间过滤），
  与聚合端点同源同库，口径一致；若数据量极大需后端增加范围参数（MF-07）。
- 未做用户级排行、导出（规格 §1.3 明确范围外）。
- 演示库 `demo.db` 为随机数据，仅用于渲染存证，非真实业务数据。

## 验证

见 `test_evidence.md`：真实 Chromium 渲染（0 console 错误）+ 固定区间指标与后端逐值比对。
