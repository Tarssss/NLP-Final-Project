# 会议室预订系统

一个轻量的会议室预订 Web 应用：查看可用性、预订会议室、取消预订。
实现依据 `design.md`（v1.0）。技术栈为 **Python 3.11 标准库 + SQLite + 原生 HTML/JS**，
无任何第三方依赖（本执行环境未安装 Node.js，故未采用任务示例的 Express 栈，理由见 design.md §4.2）。

## 环境要求
- Python 3.11+（仅标准库：`http.server`、`sqlite3`、`json`、`urllib`）
- 现代浏览器（Chrome/Edge/Firefox）

## 启动
```bash
python server.py                 # 默认 http://127.0.0.1:8000
python server.py --host 0.0.0.0 --port 8080   # 局域网访问
```
首次运行自动创建 `booking.db` 并写入 5 间会议室种子数据。

## 使用流程
1. 打开首页 → 选择日期 → 点击「查询可用性」，查看各房间 08:00–20:00 的 30 分钟时段占用情况（绿色=空闲，红色=已预订）。
2. 在「预订会议室」表单选择房间/日期/起止时间/预订人 → 提交，成功显示预订编号。
3. 在「我的预订 / 取消」列表点击「取消」→ 出现内联确认框 → 点「确认取消」完成软删除，该时段在可用性中恢复为空闲。

## API 清单
统一前缀 `/api`，JSON（UTF-8）。错误响应 `{"error": "<message>"}`。

| 方法 | 路径 | 说明 | 参数/请求体 | 成功 | 错误 |
|---|---|---|---|---|---|
| GET | `/api/rooms` | 房间列表 | — | 200 | — |
| GET | `/api/availability` | 查询可用性 | `?date=YYYY-MM-DD[&room_id=N]` | 200 | 400 日期非法 / 404 房间不存在 |
| POST | `/api/bookings` | 创建预订 | `{room_id, booker, date, start, end}` | 201 | 400/404/409 |
| GET | `/api/bookings` | 预订列表 | `?date=&booker=` | 200 | 400 |
| DELETE | `/api/bookings/{id}` | 取消预订 | — | 200 | 404/409 |

- `date`：`YYYY-MM-DD`；`start`/`end`：`HH:MM`（须为 00 或 30 分）。
- 冲突（同房间同日期时段重叠）返回 409 且不落库；重复取消返回 409。

## 运行测试
```bash
python -m unittest discover tests -v
```

## 配置项
见 `db.py` 顶部常量：`OPEN_MIN`（营业开始，默认 480=08:00）、`CLOSE_MIN`（默认 1200=20:00）、
`SLOT_MINUTES`（粒度，默认 30）、`SEED_ROOMS`（种子房间）。

## 已知限制
- 认证为「简单用户名、无密码」（design.md A3），无鉴权，适合内网小团队。
- 取消为软删除（`status=cancelled`），记录保留用于审计（A6）。
- 无管理后台 UI，房间通过种子数据配置（A7）。
- 单实例部署，SQLite 单文件。并发互斥已由 `BEGIN IMMEDIATE` 事务 + 部分唯一索引
  `uq_bookings_active_slot` 保证（BUG-01 修复）：同一房间同一天同一开始时刻只允许一条
  active 记录，20 线程并发抢同一时段实测仅 1 个 201、其余 409。跨多机/多实例部署仍需
  换用支持分布式锁或排他约束的数据库。

## 常见问题
- **端口被占用**：`python server.py --port 8080`。
- **重置数据**：删除 `booking.db` 后重启即可重新建库。
