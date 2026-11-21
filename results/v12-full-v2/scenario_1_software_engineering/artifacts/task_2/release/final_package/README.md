# 会议室预订系统 — 开发者说明（README）

一个轻量的会议室预订 Web 应用：**查看可用性、预订会议室、取消预订**。
技术栈：**Python 3.11 标准库（`http.server` + `sqlite3`）+ 原生 HTML/CSS/JS**，无第三方依赖。

> 为什么不是 Node.js + Express？本执行环境未安装 Node.js/npm，采用该栈将无法真实执行。
> 故改用等价的 Python 标准库栈，功能与 API 契约等价（详见 `design.md` §4.2）。

---

## 一、环境要求

- Python 3.11 或更高版本（仅用标准库，无需 pip 安装任何依赖）。
- 现代浏览器（Chrome / Edge / Firefox）。

```bash
python --version        # 应显示 Python 3.11.x 或更高
```

## 二、启动服务

在代码目录下执行：

```bash
python server.py
```

看到如下提示即启动成功：

```
Serving on http://127.0.0.1:8000  (Ctrl+C to stop)
```

- 首次启动会自动创建数据库文件 `booking.db` 并写入 5 间会议室种子数据，无需手动操作。
- 保持该终端窗口开启；按 `Ctrl+C` 停止服务。

可选参数：

```bash
python server.py --port 8080            # 换端口（默认 8000）
python server.py --host 0.0.0.0         # 允许局域网内其他同事访问
```

## 三、访问系统

浏览器打开：`http://127.0.0.1:8000`
（若改过端口，地址端口号需一致；局域网访问把 `127.0.0.1` 换成运行机器的 IP。）

## 四、运行测试

```bash
python -m unittest discover tests -v
```

## 五、目录结构

| 文件 | 用途 |
|---|---|
| `server.py` | HTTP 服务 + 路由 + API 处理（入口） |
| `db.py` | SQLite 连接、建表、种子数据、唯一索引 |
| `booking.py` | 业务逻辑（可用性、冲突校验、预订、取消） |
| `static/index.html`、`static/app.js`、`static/style.css` | 单页前端 |
| `tests/test_api.py` | unittest 端到端测试（9 项） |
| `booking.db` | SQLite 数据文件（首次启动自动生成） |

## 六、API 清单

统一前缀 `/api`，JSON（UTF-8）。错误响应 `{"error": "<message>"}`。

| 方法 | 路径 | 说明 | 参数/请求体 | 成功 | 错误 |
|---|---|---|---|---|---|
| GET | `/api/rooms` | 房间列表 | — | 200 | — |
| GET | `/api/availability` | 查询可用性 | `?date=YYYY-MM-DD[&room_id=N]` | 200 | 400 日期非法 / 404 房间不存在 |
| POST | `/api/bookings` | 创建预订 | `{room_id, booker, date, start, end}` | 201 | 400/404/409 |
| GET | `/api/bookings` | 预订列表 | `?date=&booker=` | 200 | 400 |
| DELETE | `/api/bookings/{id}` | 取消预订 | — | 200 | 404/409 |

## 七、配置项

见 `db.py` 顶部常量：`OPEN_MIN`（营业开始，默认 480=08:00）、`CLOSE_MIN`（默认 1200=20:00）、
`SLOT_MINUTES`（粒度，默认 30）、`SEED_ROOMS`（种子房间）。

## 八、已知限制

- 无登录鉴权（仅用户名）；取消为软删除；无管理后台 UI；单机单实例部署。
- 并发互斥由 `BEGIN IMMEDIATE` 事务 + 部分唯一索引 `uq_bookings_active_slot` 保证
  （BUG-01 修复）；跨多机部署需换用支持分布式锁的数据库。
- 未做多机分布式并发压测。

## 九、常见问题

- **端口被占用**：`python server.py --port 8080`。
- **重置数据**：删除 `booking.db` 后重启即可重新建库。
- **数据存哪里**：代码目录下的 `booking.db`（SQLite 单文件）。

---

> 修复记录：BUG-01（并发重复预订）、BUG-02（存储型 XSS）、BUG-03（过去日期）、
> BUG-04（room_id 类型契约）详见 `fix_evidence.md`；面向用户的使用指南见 `USER_GUIDE.md`。
