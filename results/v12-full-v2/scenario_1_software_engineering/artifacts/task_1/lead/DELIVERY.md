# 会议室预订系统 — 最终交付说明

一个轻量的会议室预订 Web 应用：**查看可用性、预订会议室、取消预订**。
技术栈：**Python 3.11 标准库（`http.server` + `sqlite3`）+ 原生 HTML/CSS/JS**，无任何第三方依赖。

> 为什么不是 Node.js + Express？本执行环境未安装 Node.js/npm，采用该栈将无法真实执行。
> 故改用等价的 Python 标准库栈，功能与 API 契约等价（详见 `design.md` §4.2）。

---

## 一、如何启动

### 1. 环境要求
- Python 3.11 或更高版本（仅用标准库，无需 pip 安装任何依赖）。
- 现代浏览器（Chrome / Edge / Firefox）。

检查 Python：
```bash
python --version        # 应显示 Python 3.11.x 或更高
```

### 2. 启动服务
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

### 3. 访问系统
浏览器打开：`http://127.0.0.1:8000`
（若改过端口，地址端口号需一致；局域网访问把 `127.0.0.1` 换成运行机器的 IP。）

---

## 二、如何使用

页面分三个区域：

1. **查看可用性**：选择日期 → 点「查询可用性」。显示 5 间会议室当天 08:00–20:00 每 30 分钟一段的占用情况（绿色=空闲，红色=已预订，悬停可见预订人）。
2. **预订会议室**：选择房间、日期、开始/结束时间，填写预订人姓名 → 点「提交预订」。成功显示「预订成功：#编号」。
   - 规则：时间须在 08:00–20:00 且为整点/半点；结束晚于开始；**不能选过去的日期**；同房间同时段不可重复预订；预订人不能为空。
3. **我的预订 / 取消**：列表显示所有预订，点某行「取消」→ 出现确认框 → 点「确认取消」完成（软删除，记录保留但状态变 `cancelled`，该时段恢复空闲）。

### 运行测试
```bash
python -m unittest discover tests -v
```

### 配置项
见 `db.py` 顶部常量：`OPEN_MIN`（营业开始，默认 480=08:00）、`CLOSE_MIN`（默认 1200=20:00）、
`SLOT_MINUTES`（粒度，默认 30）、`SEED_ROOMS`（种子房间）。

### 常见问题
- **端口被占用**：`python server.py --port 8080`。
- **重置数据**：删除 `booking.db` 后重启即可重新建库。
- **数据存哪里**：代码目录下的 `booking.db`（SQLite 单文件）。

---

## 三、API 清单（供技术人员参考）

统一前缀 `/api`，JSON（UTF-8）。错误响应 `{"error": "<message>"}`。

| 方法 | 路径 | 说明 | 参数/请求体 | 成功 | 错误 |
|---|---|---|---|---|---|
| GET | `/api/rooms` | 房间列表 | — | 200 | — |
| GET | `/api/availability` | 查询可用性 | `?date=YYYY-MM-DD[&room_id=N]` | 200 | 400 日期非法 / 404 房间不存在 |
| POST | `/api/bookings` | 创建预订 | `{room_id, booker, date, start, end}` | 201 | 400/404/409 |
| GET | `/api/bookings` | 预订列表 | `?date=&booker=` | 200 | 400 |
| DELETE | `/api/bookings/{id}` | 取消预订 | — | 200 | 404/409 |

---

## 四、交付物清单

| 文件 | 工作区 | 用途 |
|---|---|---|
| `server.py` | dev | HTTP 服务 + 路由 + API 处理（入口） |
| `db.py` | dev | SQLite 连接、建表、种子数据、唯一索引 |
| `booking.py` | dev | 业务逻辑（可用性、冲突校验、预订、取消） |
| `static/index.html`、`static/app.js`、`static/style.css` | dev | 单页前端 |
| `tests/test_api.py` | dev | unittest 端到端测试（9 项） |
| `README.md` | dev | 开发者运行说明 |
| `design.md` | lead | 设计文档 v1.1（含 DESIGN_CHANGE-01） |
| `USER_GUIDE.md` | release | 面向非技术用户的使用指南 v1.1 |
| `SIGN_OFF.md` | lead | 签发记录（必改项逐条闭环核对） |

---

## 五、交付状态与已知限制

- **签发状态**：Approved with unverified items（详见 `SIGN_OFF.md` §5）。
- **必改项**：6/6 全部关闭。
- **假设**：本交付基于 **0 项用户确认 + 7 项团队默认假设**（A1–A7，见 `design.md` §7/§8，均标注 `假设（未确认）`）。
- **已知限制**：无登录鉴权（仅用户名）；取消为软删除；无管理后台 UI；单机单实例部署
  （并发互斥已由 `BEGIN IMMEDIATE` 事务 + 部分唯一索引保证，跨多机部署需换用支持分布式锁的数据库）。
- **未验证项**：多机分布式并发压测未执行；签发时在线实例未运行，端到端复渲染采信 QA 真实执行证据。
