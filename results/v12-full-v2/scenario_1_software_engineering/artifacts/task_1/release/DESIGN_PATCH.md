# design.md 必改项补丁（供 lead 采纳）— MF-04 / MF-05 / MF-06

> 提出人：release（发布经理）｜ 日期：2026-11
> 依据：`lead/review.md` 必改项清单（MF-04/05/06 文件所有者为 lead）。
> 说明：`design.md` 正本在 lead 工作区，release 无写权限。本文件给出**逐条精确替换文本**，
> 请 lead 按此更新 `design.md` 后重新计算哈希并复验。
> 每条均对照实现正本核对：`dev/db.py`（UNIQUE_INDEX）、`dev/booking.py`（parse_date / get_availability）、
> `dev/README.md`（API 表）。

---

## MF-04（Medium）§3.2 未登记部分唯一索引 uq_bookings_active_slot

**问题**：实现 `db.py` 已建部分唯一索引 `uq_bookings_active_slot ON bookings(room_id,date,start_min) WHERE status='active'`（BUG-01 修复），
design.md §3.2 索引清单未登记，且无变更记录。

**定位**：§3.2 表 bookings 下方「- 索引：」一行。

**原文（old）**：
```
- 索引：`CREATE INDEX idx_bookings_room_date ON bookings(room_id, date, status);`
```

**替换为（new）**：
```
- 索引：
  - `CREATE INDEX idx_bookings_room_date ON bookings(room_id, date, status);`
  - `CREATE UNIQUE INDEX uq_bookings_active_slot ON bookings(room_id, date, start_min) WHERE status = 'active';`
    （部分唯一索引，BUG-01 修复新增：数据库层兜底，保证同一房间同一天同一开始时刻只允许一条 active 记录；
    不影响已取消记录。建索引前对历史重复 active 数据去重，保留最早一条。）
- 变更记录：DESIGN_CHANGE-01（2026-11）—— 因 BUG-01（并发重复预订）修复，新增上述部分唯一索引，
  并配合业务层 `BEGIN IMMEDIATE` 显式事务串行化「查冲突 + 插入」。
```

---

## MF-05（Medium）§2 F2 校验规则未登记第 6 条「拒绝过去日期」

**问题**：实现 `booking.py::parse_date(allow_past=False)` 在预订路径拒绝过去日期（BUG-03 修复），
design.md §2 F2 校验规则仅列 5 条，未登记该第 6 条。

**定位**：§2 F2「- 校验：」列表。

**原文（old）**：
```
- 校验：
  1. 时间必须落在营业时间内且对齐 30 分钟粒度；
  2. 结束时间 > 开始时间；
  3. 同一房间同一时段不得与已有预订重叠（冲突返回 409）；
  4. 房间必须存在（否则 404）；
  5. 预订人非空。
```

**替换为（new）**：
```
- 校验：
  1. 时间必须落在营业时间内且对齐 30 分钟粒度；
  2. 结束时间 > 开始时间；
  3. 同一房间同一时段不得与已有预订重叠（冲突返回 409）；
  4. 房间必须存在（否则 404）；
  5. 预订人非空；
  6. 日期不得为过去日期（否则 400 `date must not be in the past`）。
     （BUG-03 修复新增；注意：可用性查询 F1 仍允许过去日期，便于查看历史。）
```

---

## MF-06（Low）§5 API 表 GET /api/availability 缺 404 错误码

**问题**：实现 `booking.py::get_availability` 在 `room_id` 不存在时返回 404，
`dev/README.md` API 表已列「400 日期非法 / 404 房间不存在」，design.md §5 仅列「400 日期非法」，三方不一致。

**定位**：§5 API 表 `GET /api/availability` 行的「错误码」列。

**原文（old）**：
```
| GET | `/api/availability` | 查询可用性 | `?date=YYYY-MM-DD[&room_id=N]` | 200 | 400 日期非法 |
```

**替换为（new）**：
```
| GET | `/api/availability` | 查询可用性 | `?date=YYYY-MM-DD[&room_id=N]` | 200 | 400 日期非法 / 404 房间不存在 |
```

---

## 采纳后建议

1. 更新 `design.md` 版本号（如 v1.0 → v1.1）并在文末或 §3.2 登记上述 DESIGN_CHANGE-01。
2. 重新计算 `design.md` SHA-256 并在交接中声明，供复验方比对。
3. 可选（评审建议项 SG-01）：§5.2 示例响应补全 `capacity`/`location`（availability）与 `created_at`（POST），
   属描述完整性改进，非阻断。
