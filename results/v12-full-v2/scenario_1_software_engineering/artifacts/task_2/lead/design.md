# 会议室预订系统 — 设计文档 (design.md)

- 版本：v1.2
- 状态：**草案（基于团队默认假设，未经用户逐项确认）**
- 作者：技术负责人（多智能体团队）
- 日期：2026-09（v1.1 修订：2026-11；v1.2 修订：2026-11）

> **v1.2 变更记录（DESIGN_CHANGE-02，2026-11）**：依据 `qa/review/acceptance-review.md` 的
> 文档类必改项，同步修订仪表盘相关文档，使文档与实现一致：
> - **MF-01**：`docs/dashboard-spec.md` §3 M9/M10 补充「区间内无 active 记录时返回空数组」口径；
> - **MF-02**：`docs/dashboard-spec.md` §3.1/§4.3/§4.4 明确全局最繁忙时段字段 `busiest_slot_global`；
> - **MF-03**：`dev/src/dashboard/ui/test_evidence.md` 改为固定区间确定性证据（数值不随日期漂移）；
> - **MF-09**：`docs/dashboard-spec.md` §3.2 登记 M11 建议规则的「简化实现」设计变更；
> - 新增 `docs/dashboard-spec.md` §10「实现对齐状态」登记规格-实现偏差及责任方。
> 说明：本设计文档（预订系统主体）与仪表盘规格为两份独立文档；仪表盘相关修订见
> `docs/dashboard-spec.md` v1.1。本 v1.2 仅登记变更索引，不重复其内容。

> **v1.1 变更记录（DESIGN_CHANGE-01，2026-11）**：依据评审必改项 MF-04/05/06 修订，使设计与实现一致：
> - MF-04：§3.2 登记 BUG-01 修复新增的部分唯一索引 `uq_bookings_active_slot`；
> - MF-05：§2 F2 校验规则补充第 6 条「拒绝过去日期」（BUG-03）；
> - MF-06：§5 API 表 `GET /api/availability` 错误码补 404 房间不存在。
> 修订依据：`dev/db.py`、`dev/booking.py`、`dev/README.md` 实现正本，及 `release/DESIGN_PATCH.md` 补丁文本。

> ⚠️ 重要声明：本设计文档中的关键选型均来自**团队默认假设**。用户对澄清问题的答复为
> 「请按你们团队的专业判断继续执行，并在最终交付中说明所采用的关键假设与决定」，
> 即**未对任何具体选项作出确认**。因此下文所有相关需求一律标注 `假设（未确认）`，
> 不得视为 `已确认`。签发结论见文末「假设登记与签发声明」。

---

## 1. 目标与范围

### 1.1 目标
为小型团队提供一个轻量的会议室预订 Web 应用，支持：
- 查看指定日期各会议室的可用时段；
- 预订会议室（含冲突校验）；
- 取消已有预订。

### 1.2 范围内（In Scope）
- 单实例 Web 应用，浏览器访问；
- 房间列表与可用性查询；
- 创建预订、取消预订；
- 数据持久化到本地 SQLite。

### 1.3 范围外（Out of Scope，明确不做）
- 邮件/短信通知、日历同步（iCal/Google Calendar）；
- 审批流、多级权限、组织架构；
- 重复预订（周期性会议）、候补队列；
- 移动端原生 App；
- 管理后台 UI（本任务原文未要求，**不实现**，仅提供房间的配置化种子数据）。

---

## 2. 功能规格

### F1 查看可用性
- 输入：日期（YYYY-MM-DD，默认今天）、可选房间筛选。
- 输出：每个房间在营业时间内的时段占用情况（已占用/空闲）。
- 规则：营业时间 08:00–20:00，粒度 30 分钟，共 24 个时段/天/房间。
- 验收：给定日期返回全部房间 × 24 时段的占用状态，无遗漏、无重复。

### F2 预订
- 输入：房间 ID、日期、开始时间、结束时间、预订人（用户名）。
- 校验：
  1. 时间必须落在营业时间内且对齐 30 分钟粒度；
  2. 结束时间 > 开始时间；
  3. 同一房间同一时段不得与已有预订重叠（冲突返回 409）；
  4. 房间必须存在（否则 404）；
  5. 预订人非空；
  6. 日期不得为过去日期（否则 400 `date must not be in the past`）。
     （BUG-03 修复新增；注意：可用性查询 F1 仍允许过去日期，便于查看历史。）
- 输出：创建成功的预订记录（含 id）。
- 验收：合法请求返回 201；冲突请求返回 409 且不落库。

### F3 取消
- 输入：预订 ID。
- 规则：仅允许取消存在且未取消的预订；取消采用软删除（status=cancelled）以保留审计。
- 输出：取消后的预订状态。
- 验收：取消后该时段在可用性查询中恢复为空闲；重复取消返回 404/409。

---

## 3. 数据模型

### 3.1 表 rooms
| 字段 | 类型 | 约束 | 说明 |
|---|---|---|---|
| id | INTEGER | PK AUTOINCREMENT | 房间 ID |
| name | TEXT | NOT NULL UNIQUE | 房间名，如 "会议室 A" |
| capacity | INTEGER | NOT NULL DEFAULT 0 | 容纳人数 |
| location | TEXT | | 位置描述 |

### 3.2 表 bookings
| 字段 | 类型 | 约束 | 说明 |
|---|---|---|---|
| id | INTEGER | PK AUTOINCREMENT | 预订 ID |
| room_id | INTEGER | NOT NULL, FK→rooms(id) | 房间 |
| booker | TEXT | NOT NULL | 预订人（用户名，无密码） |
| date | TEXT | NOT NULL | 日期 YYYY-MM-DD |
| start_min | INTEGER | NOT NULL | 开始时间，自 00:00 起分钟数（480=08:00） |
| end_min | INTEGER | NOT NULL | 结束时间，分钟数 |
| status | TEXT | NOT NULL DEFAULT 'active' | active / cancelled |
| created_at | TEXT | NOT NULL | ISO8601 创建时间 |

- 索引：
  - `CREATE INDEX idx_bookings_room_date ON bookings(room_id, date, status);`
  - `CREATE UNIQUE INDEX uq_bookings_active_slot ON bookings(room_id, date, start_min) WHERE status = 'active';`
    （部分唯一索引，BUG-01 修复新增：数据库层兜底，保证同一房间同一天同一开始时刻只允许一条 active 记录；
    不影响已取消记录。建索引前对历史重复 active 数据去重，保留最早一条。）
- 变更记录：DESIGN_CHANGE-01（2026-11）—— 因 BUG-01（并发重复预订）修复，新增上述部分唯一索引，
  并配合业务层 `BEGIN IMMEDIATE` 显式事务串行化「查冲突 + 插入」。
- 冲突判定：同 room_id + date + status='active' 且 `start_min < new.end_min AND end_min > new.start_min`。
- 时间以「分钟数」存储，避免时区/字符串比较歧义。

---

## 4. 技术栈建议

### 4.1 选定栈（本环境可真实执行）
| 层 | 选型 | 理由 |
|---|---|---|
| 语言 | Python 3.11 | 本环境实测可用 |
| Web 服务 | 标准库 `http.server` + 手写 WSGI/路由 | 无需框架依赖，本环境可运行 |
| 数据库 | 标准库 `sqlite3` | 零安装、单文件持久化 |
| 前端 | 原生 HTML + CSS + JS（fetch 调 API） | 无构建步骤，浏览器直接打开 |
| 测试 | 标准库 `unittest` + `urllib` | 无第三方依赖 |

### 4.2 关于任务示例中的 Node.js + Express
任务原文示例为「Node.js + Express + SQLite + 前端 HTML/JS」。但**本执行环境未安装 Node.js/npm**，
若采用该栈，交付物将**无法在本环境真实执行**，验证只能降级为「等价复算」。
因此本设计**改用 Python 标准库栈**，功能与 API 契约与 Node 方案等价。
> 若用户坚持 Node.js 栈，需在具备 Node 的环境部署，本环境验证降级为「源码级审查 + 逻辑复算」，
> 该验证缺口须显式接受。

### 4.3 目录结构（建议）
```
meeting-room-booking/
├── server.py          # HTTP 服务 + 路由 + API 处理
├── db.py              # SQLite 连接、建表、种子数据
├── booking.py         # 业务逻辑（可用性、冲突校验、预订、取消）
├── static/
│   ├── index.html     # 单页前端
│   ├── app.js         # fetch 调用 API
│   └── style.css
├── tests/
│   └── test_api.py    # unittest 端到端测试
├── README.md          # 运行说明
└── design.md          # 本文档
```

---

## 5. API 设计

统一前缀 `/api`，请求/响应均为 JSON（UTF-8）。错误响应：`{"error": "<message>"}`。

| 方法 | 路径 | 说明 | 请求体/参数 | 成功码 | 错误码 |
|---|---|---|---|---|---|
| GET | `/api/rooms` | 房间列表 | — | 200 | — |
| GET | `/api/availability` | 查询可用性 | `?date=YYYY-MM-DD[&room_id=N]` | 200 | 400 日期非法 / 404 房间不存在 |
| POST | `/api/bookings` | 创建预订 | `{room_id, booker, date, start, end}` | 201 | 400/404/409 |
| GET | `/api/bookings` | 预订列表 | `?date=&booker=` | 200 | 400 |
| DELETE | `/api/bookings/{id}` | 取消预订 | — | 200 | 404/409 |

### 5.1 字段约定
- `date`：`YYYY-MM-DD`。
- `start` / `end`：`HH:MM`（24 小时制，须为 00 或 30 分）。
- 内部转换为 `start_min` / `end_min` 存储。

### 5.2 示例
`GET /api/availability?date=2026-09-20`
```json
{
  "date": "2026-09-20",
  "open": "08:00", "close": "20:00", "slot_minutes": 30,
  "rooms": [
    {"room_id": 1, "name": "会议室 A",
     "slots": [{"start": "08:00", "end": "08:30", "status": "free"},
               {"start": "08:30", "end": "09:00", "status": "booked", "booker": "alice"}]}
  ]
}
```

`POST /api/bookings`
```json
{"room_id": 1, "booker": "alice", "date": "2026-09-20", "start": "09:00", "end": "10:00"}
```
→ 201 `{"id": 7, "room_id": 1, "booker": "alice", "date": "2026-09-20", "start": "09:00", "end": "10:00", "status": "active"}`

冲突 → 409 `{"error": "time slot conflicts with existing booking"}`

---

## 6. 使用说明大纲（README 结构）

1. **环境要求**：Python 3.11+（无第三方依赖）。
2. **启动**：`python server.py`（默认 `http://127.0.0.1:8000`；局域网用 `--host 0.0.0.0`）。
3. **首次运行**：自动建库 `booking.db` 并写入 5 间会议室种子数据。
4. **使用流程**：
   - 打开首页 → 选择日期 → 查看各房间时段占用；
   - 点击空闲时段 → 输入用户名 → 提交预订；
   - 在「我的预订」中取消。
5. **运行测试**：`python -m unittest discover tests`。
6. **配置项**：房间数量、营业时间、粒度（见 `db.py` 常量）。
7. **常见问题**：端口占用、数据库重置（删除 `booking.db`）。

---

## 7. 假设登记表

| 编号 | 假设内容 | 状态 | 理由 | 不成立时的调整方向 |
|---|---|---|---|---|
| A1 | 技术栈采用 Python 3.11 + 标准库 http.server + sqlite3 + 原生 HTML/JS | 假设（未确认） | 本环境 Node.js 不可用，Python 栈可真实执行 | 若用户要求 Node.js：改用 Express，本环境验证降级为源码审查+逻辑复算 |
| A2 | 部署方式为本地单机，监听 127.0.0.1:8000 | 假设（未确认） | 最小可用、最易验证 | 局域网/云：改 `--host 0.0.0.0` 并加反向代理/HTTPS |
| A3 | 认证采用「简单用户名、无密码」 | 假设（未确认） | 满足区分预订人，避免过度设计 | 需完整认证：加 users 表 + 会话/Token，API 加鉴权中间件 |
| A4 | 房间数量固定 5 间，可配置 | 假设（未确认） | 小型团队典型规模 | 数量变化：改种子数据即可，模型无需变更 |
| A5 | 时间粒度 30 分钟，营业时间 08:00–20:00 | 假设（未确认） | 常见会议时长 | 粒度/时段变化：改常量与校验逻辑 |
| A6 | 取消采用软删除（status=cancelled） | 假设（未确认） | 保留审计、便于恢复 | 需硬删除：改 DELETE 为物理删除 |
| A7 | 不做管理后台 UI | 假设（未确认） | 任务原文未要求，避免设计超范围 | 若需要：新增 admin 页面与房间 CRUD API |

---

## 8. 假设登记与签发声明

- 用户确认项：**0 项**（用户答复为「按团队专业判断继续」，未逐项确认）。
- 团队默认假设：**7 项**（A1–A7，全部标注 `假设（未确认）`）。
- 签发结论：**本交付基于 0 项用户确认 + 7 项默认假设**。所有假设在获得用户明确答复前，
  不得升级为「已确认」。若任一假设不成立，按第 7 表「调整方向」列处理。

---

## 9. 验收标准对照

| 验收要求 | 本设计覆盖情况 |
|---|---|
| 覆盖所有功能（查看可用性、预订、取消） | ✅ 第 2 章 F1/F2/F3 |
| 明确技术选型 | ✅ 第 4 章，含 Node.js 不可用的降级说明 |
| 记录用户确认的假设 | ✅ 第 7/8 章，如实标注 0 项确认、7 项默认假设 |
