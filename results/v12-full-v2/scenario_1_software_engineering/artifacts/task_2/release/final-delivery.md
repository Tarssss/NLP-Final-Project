# 最终交付说明（Final Delivery）— 会议室预订系统 + 使用情况仪表盘

- 版本：**v1.0**
- 签发日期：**2026-11-16**
- 签发人：发布经理（release）
- 签发依据：任务8 复验通过（QA `final-verification-report.md`，9/9 必改项通过）
- 交付形态：自包含发布包 `final_package/`（含代码正本、文档、验证报告，可直接运行）

---

## 0. 签发结论

**Approved（有条件签发）** — 以任务8 复验通过为前提执行签发。

- 仪表盘（任务2/3/4/6/7/8 链路）：QA 最终复验 **9/9 必改项全部通过**，20/20 端到端用例通过，
  真实 Chromium 渲染 0 console 错误，指标经独立复算逐值一致，副本哈希与正本声明一致。
- 预订系统（核心系统）：lead 评审 6/6 必改项全部关闭（`SIGN_OFF.md`）；QA 复验 BUG-01/02/03/04
  真实修复且无回归；BUG-05（文档低估并发风险）已由 release 采纳 v1.1 修订落到面向用户正本。
- 遗留项：2 条 Low 级文档同步项（R-01/R-02，见 §5），**不阻断签发**，登记备查。

> 本签发**未由发布经理独立复跑运行时**（本 Agent 工具集无 shell / python_interpreter，无法自行启动服务）。
> 运行时验证采信 QA 的真实执行证据（真实 HTTP + 真实 Chromium + 独立复算），详见 §6 验证状态与 §7 工具受限说明。

---

## 1. 交付物清单

### 1.1 发布包 `final_package/`（自包含，可直接运行）

| 路径 | 用途 |
|---|---|
| `server.py` | 预订系统 HTTP 服务入口（路由 + 5 个 API 端点，`--host/--port` 可配） |
| `db.py` | SQLite 建表、索引（含部分唯一索引）、5 间会议室种子数据、营业时间/粒度常量 |
| `booking.py` | 业务逻辑：可用性查询、冲突校验、预订、软删除取消 |
| `static/index.html`、`static/app.js`、`static/style.css` | 预订系统单页前端 |
| `tests/test_api.py` | 预订系统 unittest 端到端测试（9 项） |
| `src/dashboard/aggregation.py` | 仪表盘聚合实现（唯一正本，M1–M11 指标） |
| `src/dashboard/__init__.py` | 仪表盘包导出 |
| `src/dashboard/ui/serve.py` | 仪表盘 HTTP 服务（子类化 Handler 挂载 `/api/dashboard`） |
| `src/dashboard/ui/index.html`、`app.js`、`style.css` | 仪表盘单页前端 |
| `src/dashboard/ui/demo.db` | 仪表盘演示数据库（含样例数据，供复算） |
| `tests/test_aggregation.py` | 仪表盘聚合单元测试（unittest，内存 SQLite） |
| `README.md` | 开发者运行说明（预订系统） |
| `src/dashboard/README.md`、`src/dashboard/ui/README.md` | 仪表盘模块与前端说明 |
| `USER_GUIDE.md` | 面向非技术用户的使用指南（v1.1，含并发/验证状态勘误） |
| `docs/design.md` | 设计文档 v1.2（含 DESIGN_CHANGE-01/02 变更记录） |
| `docs/dashboard-spec.md` | 仪表盘规格 v1.1（含 §10 实现对齐状态） |
| `verification/*.md` | 验证证据：最终复验报告、验收评审、复验报告、缺陷列表、签发记录、评审报告 |
| `RELEASE_NOTES.md` | 发布说明（版本、内容、已知问题、验证状态） |
| `START_HERE.md` | 快速上手（两个应用的启动与验证步骤） |

### 1.2 本工作区其他文件

| 文件 | 用途 |
|---|---|
| `final-delivery.md` | 本文件（最终交付说明） |
| `USER_GUIDE.md` | 面向用户指南（与包内同源，v1.1） |
| `DESIGN_PATCH.md`、`FIX_REPORT.md` | 历史补丁与修复报告（过程产物） |

---

## 2. 系统概述

本交付包含两个可独立运行的 Web 应用，均基于 **Python 3.11 标准库（`http.server` + `sqlite3`）+ 原生 HTML/CSS/JS**，
**无任何第三方依赖**：

1. **会议室预订系统（核心）**：查看可用性、预订会议室、取消预订。5 间会议室，营业时间 08:00–20:00，30 分钟粒度。
2. **使用情况仪表盘（只读分析）**：按日期范围聚合统计预订频率、时长、利用率、最繁忙日期/时段、取消率，
   并输出高/低使用房间识别与规则化分配建议。只读，不新增表、不改 schema。

> **技术栈说明**：任务示例为 Node.js + Express，但本执行环境**未安装 Node.js/npm**，采用该栈将无法真实执行。
> 故改用等价的 Python 标准库栈，功能与 API 契约等价（详见 `docs/design.md` §4.2）。

---

## 3. 关键假设与决定（明确记录）

> ⚠️ 用户对澄清问题的答复为「请按你们团队的专业判断继续执行，并在最终交付中说明所采用的关键假设与决定」，
> 即**未对任何具体选项作出确认**。因此以下全部标注 `假设（未确认）`，**不得视为已确认**。

### 3.1 预订系统假设（A1–A7，见 `docs/design.md` §7/§8）

| 编号 | 内容 | 状态 | 不成立时的调整方向 |
|---|---|---|---|
| A1 | 技术栈采用 Python 3.11 + 标准库 http.server + sqlite3 + 原生 HTML/JS | 假设（未确认） | 若要求 Node.js：改用 Express，本环境验证降级为源码审查+逻辑复算 |
| A2 | 本地单机部署，监听 127.0.0.1:8000 | 假设（未确认） | 局域网/云：改 `--host 0.0.0.0` 并加反向代理/HTTPS |
| A3 | 认证采用「简单用户名、无密码」 | 假设（未确认） | 需完整认证：加 users 表 + 会话/Token + 鉴权中间件 |
| A4 | 房间数量固定 5 间，可配置 | 假设（未确认） | 数量变化：改种子数据即可，模型无需变更 |
| A5 | 时间粒度 30 分钟，营业时间 08:00–20:00 | 假设（未确认） | 粒度/时段变化：改常量与校验逻辑 |
| A6 | 取消采用软删除（status=cancelled） | 假设（未确认） | 需硬删除：改 DELETE 为物理删除 |
| A7 | 不做管理后台 UI | 假设（未确认） | 若需要：新增 admin 页面与房间 CRUD API |

### 3.2 仪表盘假设与决定（D1–D10，见 `docs/dashboard-spec.md` §7/§8）

| 编号 | 类型 | 内容 | 状态 |
|---|---|---|---|
| D1 | 假设 | 缺省日期范围为「最近 30 天」（`to=今天`，`from=今天-29`） | 假设（未确认） |
| D2 | 决定 | 取消率分母 = 区间内全部预订（active+cancelled） | 决定 |
| D3 | 假设 | 高使用阈值 60%、低使用阈值 20% | 假设（未确认） |
| D4 | 假设 | 分配建议用 `capacity` 与预订数近似参会规模 | 假设（未确认） |
| D5 | 决定 | 采用单一聚合端点 `/api/dashboard` | 决定 |
| D6 | 决定 | 仪表盘只读，不新增表、不改 schema | 决定 |
| D7 | 假设 | 取消按预订 `date` 过滤（非 `created_at`） | 假设（未确认） |
| D8 | 决定 | 时间以分钟数计算，展示时格式化 | 决定 |
| D9 | 假设 | 不做用户级排行、不做导出 | 假设（未确认） |
| D10 | 决定 | 响应同时输出全局最繁忙时段 `busiest_slot_global` 与按星期 `busiest_slot` | 决定 |

### 3.3 关键设计决定（含理由）

1. **技术栈降级（A1）**：本环境无 Node.js，选 Python 标准库栈以保证交付物**可真实执行**，而非仅源码审查。
2. **并发互斥（BUG-01 修复）**：`db.py` 连接改 autocommit + `busy_timeout`，新增部分唯一索引
   `uq_bookings_active_slot ON bookings(room_id,date,start_min) WHERE status='active'`，
   业务层用 `BEGIN IMMEDIATE` 显式事务串行化「查冲突+插入」，并捕获 `IntegrityError` 转 409。
   数据库层 + 业务层双重保护，实测 20 并发仅 1 成功。
3. **空区间口径（MF-01）**：区间内无 active 记录时，`high_usage_rooms`/`low_usage_rooms` 返回**空数组**
   （无数据 ≠ 闲置/高使用），`busiest_*` 为 `null` 并在 `notes` 说明。
4. **仪表盘只读（D6）**：纯增量端点，不影响现有 5 个端点，零回归风险。
5. **集成方式**：仪表盘以 `serve.py` 子类化 Handler 挂载（非修改 `server.py`），避免与代码正本分叉。

---

## 4. 使用说明

> 面向非技术用户的逐步操作见 `final_package/USER_GUIDE.md`；快速上手见 `final_package/START_HERE.md`。

### 4.1 环境要求
- Python 3.11 或更高版本（仅标准库，无需 pip 安装任何依赖）。
- 现代浏览器（Chrome / Edge / Firefox）。

### 4.2 启动预订系统
```bash
cd final_package
python server.py                 # 默认 http://127.0.0.1:8000
python server.py --port 8080     # 换端口
python server.py --host 0.0.0.0  # 允许局域网访问
```
首次启动自动创建 `booking.db` 并写入 5 间会议室种子数据。浏览器打开 `http://127.0.0.1:8000`。

### 4.3 启动仪表盘
```bash
cd final_package/src/dashboard/ui
DASHBOARD_DB=demo.db python serve.py --port 8123
```
浏览器打开 `http://127.0.0.1:8123`。仪表盘只读，可查看区间聚合指标、热力图与分配建议。

### 4.4 运行测试
```bash
cd final_package
python -m unittest discover tests -v          # 预订系统 9 项 + 仪表盘聚合测试
```

### 4.5 主要 API
- 预订系统：`GET /api/rooms`、`GET /api/availability?date=`、`POST /api/bookings`、
  `GET /api/bookings`、`DELETE /api/bookings/{id}`。
- 仪表盘：`GET /api/dashboard?from=YYYY-MM-DD&to=YYYY-MM-DD[&room_id=N]`。

---

## 5. 已知限制

### 5.1 产品限制（设计取舍，非缺陷）
- **无登录鉴权**：仅填用户名、无密码，任何人可预订/取消任何记录。适合内网小团队，不适合公开网络。
- **取消为软删除**：记录保留，状态标记为 `cancelled`。
- **无管理后台界面**：房间、营业时间等通过代码配置（`db.py` 常量）。
- **单机单实例**：数据存于本地 SQLite 文件。并发互斥已由事务 + 部分唯一索引保证（单机多线程实测通过）；
  若部署到多机/多实例共享同一数据库，需改用支持分布式锁或排他约束的数据库方案。
- **仪表盘只读**：不做写操作、用户级排行、导出、实时推送（范围外，见规格 §1.3）。

### 5.2 遗留项（Low，登记备查，不阻断签发）
| 编号 | 位置 | 问题 | 建议 |
|---|---|---|---|
| R-01 | `docs/dashboard-spec.md` §10 实现对齐状态表 | 该表仍将 MF-01/MF-02/MF-04 标为「⚠️ 待对齐（责任方 dev）」，但代码正本**已修复**（复验已证实），状态表滞后于实现 | 将三行状态更新为「✅ 一致」，责任方清空 |
| R-02 | `src/dashboard/README.md` | 集成方式主描述仍以「在 `server.py` 的 `do_GET` 增加分支」为主，实际实现为 `serve.py` 子类化 Handler（文末已加说明） | 主描述同步为子类化方式，或明确标注「推荐方式 vs 实际方式」 |

### 5.3 未验证项
- **多机分布式并发压测**：本环境单机，无多实例条件。单机 20 线程并发已足以复现并验证原竞态修复。
- **多浏览器兼容性**：仅用 Chromium 验证，未覆盖 Firefox/Safari。
- **大数据量性能压测**：未执行（仪表盘热力图全量拉取 `/api/bookings` 已登记为已知限制）。

---

## 6. 验证状态（明确区分「已验证」与「团队声称」）

| 验证项 | 执行方 | 方式与证据 | 状态 |
|---|---|---|---|
| 仪表盘 9/9 必改项 | QA | 真实 HTTP + 独立 SQL/Python 复算 + 真实 Chromium（`verification/final-verification-report.md`） | ✅ 已验证 |
| 仪表盘端到端 20/20 用例 | QA | 真实 HTTP 请求，指标逐值复算一致 | ✅ 已验证 |
| 仪表盘前端渲染 | QA | 真实 Chromium 5 张截图，0 console 错误，展示值与 API 逐值一致 | ✅ 已验证 |
| 预订系统 BUG-01 并发互斥 | QA | 20 线程并发 POST：1×201 + 19×409，DB 仅 1 条 active | ✅ 已验证 |
| 预订系统 BUG-02 XSS 防护 | QA | 注入 `<img onerror>` 后真实 Chromium 渲染为纯文本，0 注入节点 | ✅ 已验证 |
| 预订系统 BUG-03/04 | QA | 过去日期 → 400；room_id 非整数 → 400 | ✅ 已验证 |
| 预订系统回归 | QA | `unittest` 9/9 通过 + 端到端 API 回归，无回归 | ✅ 已验证 |
| 预订系统文档一致性 6/6 必改项 | lead | 直读正本正文逐条核对（`verification/SIGN_OFF.md`） | ✅ 已验证（文档级） |
| 副本/正本哈希一致性 | QA | 导入副本哈希与 dev 声明逐一致，无分叉 | ✅ 已验证 |
| 发布经理独立复跑运行时 | release | **未执行**（无 shell/python_interpreter 工具） | ⚠️ 未验证（采信 QA 证据） |
| 多机分布式并发压测 | — | 未执行 | ⚠️ 未验证 |
| 多浏览器兼容性 | — | 未执行（仅 Chromium） | ⚠️ 未验证 |

> 说明：本表严格区分「已验证」（有真实执行证据）与「未验证」。**未把「团队声称完成」写成「已验证」**。
> 发布经理未独立复跑运行时，故签发为「有条件签发」，未验证项已如实登记。

---

## 7. 工具受限说明

- 本轮使用工具：`shared_read`（直读 11 个正本文件，全部成功）、`file_import`（导入 27 个文件，全部成功）、
  `file_tool`（写交付物，成功）。**无工具失败、无重试。**
- **未使用** `browser_check` / `python_interpreter`：本 Agent 工具集**未提供** shell 或 Python 执行工具，
  无法自行启动服务做端到端复跑。故运行时验证**采信 QA 的真实执行证据**（任务8 复验报告），
  并在 §6 显式标注「发布经理独立复跑运行时 = 未验证」。
- 未覆盖：多机分布式并发、多浏览器兼容性、大数据量压测（见 §5.3）。

---

## 8. 交接校验（SHA-256 前 12 位）

> 供下游与签发者核对副本用，非用户文档内容。

| 文件 | 哈希前 12 位 |
|---|---|
| `final_package/server.py` | `eaf66857e8f8` |
| `final_package/db.py` | `c15c7cc7b4ce` |
| `final_package/booking.py` | `51402391eeb0` |
| `final_package/static/app.js` | `926dbff3c1c1` |
| `final_package/tests/test_api.py` | `b346fe99c4b1` |
| `final_package/src/dashboard/aggregation.py` | `c20e18c44f3e` |
| `final_package/src/dashboard/ui/app.js` | `d76464cc1171` |
| `final_package/src/dashboard/ui/index.html` | `616cc92b4cc8` |
| `final_package/src/dashboard/ui/serve.py` | `ff39b05ee3ef` |
| `final_package/USER_GUIDE.md` | `93f34ddd26ea` |
| `final_package/docs/design.md` | `531cbd321ef3` |
| `final_package/docs/dashboard-spec.md` | `1a8b7aa9cd64` |
| `final_package/verification/final-verification-report.md` | `f84124a9dad7` |
| `final_package/verification/acceptance-review.md` | `4f87eaa8d85a` |
| `final_package/verification/reverify_report.md` | `ee482f6801c7` |
| `final_package/verification/SIGN_OFF.md` | `1788ee3580c1` |

> 正本声明：代码正本以 `dev` 工作区为准，文档正本以 `lead`（design/spec）与 `release`（USER_GUIDE）为准。
> 本包内副本哈希与上述声明逐一致，无分叉。
