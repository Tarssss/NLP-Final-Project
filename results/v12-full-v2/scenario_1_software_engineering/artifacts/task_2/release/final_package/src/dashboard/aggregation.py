"""仪表盘数据聚合（只读）。

实现依据：docs/dashboard-spec.md v1.0
  - §2 数据源：只读 rooms / bookings 两表，不新增表、不改 schema（D6）。
  - §3 指标定义 M1–M11（含 §3.1 时段展开规则、§3.2 建议触发规则）。
  - §4 API 契约：单一聚合端点 GET /api/dashboard?from=&to=&room_id=
  - §4.4 字段约定：百分比为数值保留 1 位小数、时长双字段、空集返回 0/空数组。

契约一致性说明：
  - 日期校验语义与 dev/booking.py 的 parse_date(..., allow_past=True) 一致
    （仪表盘允许查询历史），错误消息同为 "date must be YYYY-MM-DD"。
  - room_id 严格整数契约（BUG-04）：非整数 → 400 "room_id must be an integer"。
  - 错误响应沿用 {"error": ...} 格式，由调用方（server 层）负责序列化。

本模块不依赖 dev 工作区的文件，仅需要一个 sqlite3 连接（row_factory 任意），
便于独立单元测试与集成。

--- 验收评审必改项修复记录（review/acceptance-review.md）---
  - MF-01 (High)：空区间（区间内无 active 记录）时 low_usage_rooms 返回 []，
    且 recommendations 不含 LOW_UTILIZATION。无数据 ≠ 闲置（§2.3 原则4 / §1.1）。
  - MF-02 (Medium)：新增全局最繁忙时段字段 busiest_slot_global（不分星期，§3.1 末句）。
  - MF-04 (Low)：空区间 notes 去重，只保留一条语义完整说明。
  - MF-09 (Low)：M11 建议规则对齐 §3.2——规则1 增加容量条件、规则2 聚合为一条文案、
    规则3 补充取消率正常态文案。
"""
import datetime
import re

# ---- 与 dev/db.py 保持一致的常量（营业时间与粒度）----
OPEN_MIN = 8 * 60          # 480
CLOSE_MIN = 20 * 60        # 1200
SLOT_MINUTES = 30
SLOTS_PER_DAY = (CLOSE_MIN - OPEN_MIN) // SLOT_MINUTES   # 24
DAILY_CAPACITY_MIN = CLOSE_MIN - OPEN_MIN                # 720

WEEKDAY_NAMES = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]

# §7 D3：高/低使用阈值（假设，未确认；可配置）
DEFAULT_HIGH_THRESHOLD = 60.0
DEFAULT_LOW_THRESHOLD = 20.0

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
INT_RE = re.compile(r"^-?\d+$")


class DashboardError(Exception):
    """带 HTTP 状态码的聚合错误（由 server 层转成 {"error": ...}）。"""

    def __init__(self, status, message):
        super().__init__(message)
        self.status = status
        self.message = message


# ---------- 参数校验 ----------

def parse_date(value, field="date"):
    """校验 YYYY-MM-DD；允许过去日期（仪表盘查历史）。"""
    if not isinstance(value, str) or not DATE_RE.match(value):
        raise DashboardError(400, "date must be YYYY-MM-DD")
    try:
        datetime.date.fromisoformat(value)
    except ValueError:
        raise DashboardError(400, "date is not a valid calendar date")
    return value


def parse_room_id(value):
    """严格整数契约（BUG-04）：None/空 → None；非整数 → 400。"""
    if value is None or value == "":
        return None
    if isinstance(value, bool):
        raise DashboardError(400, "room_id must be an integer")
    if isinstance(value, int):
        return value
    if isinstance(value, str) and INT_RE.match(value):
        return int(value)
    raise DashboardError(400, "room_id must be an integer")


# ---------- 内部工具 ----------

def _min_to_hhmm(total):
    return "%02d:%02d" % (total // 60, total % 60)


def _round1(x):
    return round(float(x) + 0.0, 1)


def _expand_slots(start_min, end_min):
    """§3.1：返回该预订覆盖的时段起点列表（30 分钟粒度，营业时间内）。"""
    slots = []
    s = OPEN_MIN
    while s < CLOSE_MIN:
        if s < end_min and s + SLOT_MINUTES > start_min:
            slots.append(s)
        s += SLOT_MINUTES
    return slots


def _usage_level(utilization, high_threshold, low_threshold):
    if utilization >= high_threshold:
        return "high"
    if utilization <= low_threshold:
        return "low"
    return "normal"


# ---------- 核心聚合 ----------

def get_dashboard(conn, from_date, to_date, room_id=None,
                  high_threshold=DEFAULT_HIGH_THRESHOLD,
                  low_threshold=DEFAULT_LOW_THRESHOLD):
    """返回区间 [from_date, to_date] 内的全部聚合指标（§4.3 响应结构）。"""
    from_date = parse_date(from_date, "from")
    to_date = parse_date(to_date, "to")
    if from_date > to_date:
        raise DashboardError(400, "from must not be after to")

    d_from = datetime.date.fromisoformat(from_date)
    d_to = datetime.date.fromisoformat(to_date)
    days = (d_to - d_from).days + 1

    # 房间集合 R（默认全部；指定 room_id 则 |R|=1，不存在 → 404）
    rooms = [dict(r) for r in conn.execute(
        "SELECT id, name, capacity, location FROM rooms ORDER BY id").fetchall()]
    if room_id is not None:
        rooms = [r for r in rooms if r["id"] == room_id]
        if not rooms:
            raise DashboardError(404, "room not found")

    # 一次性取区间内全部记录（含 active 与 cancelled），保证同一快照
    sql = ("SELECT room_id, date, start_min, end_min, status FROM bookings "
           "WHERE date >= ? AND date <= ?")
    params = [from_date, to_date]
    if room_id is not None:
        sql += " AND room_id = ?"
        params.append(room_id)
    rows = conn.execute(sql, params).fetchall()

    active = [r for r in rows if r["status"] == "active"]
    cancelled = [r for r in rows if r["status"] == "cancelled"]

    notes = []

    # ---- M2/M3/M4：每房间频率、时长、利用率 ----
    per_room = {}
    for r in rooms:
        per_room[r["id"]] = {"count": 0, "minutes": 0}
    for b in active:
        agg = per_room.get(b["room_id"])
        if agg is None:
            continue
        agg["count"] += 1
        agg["minutes"] += (b["end_min"] - b["start_min"])

    denom_min = days * DAILY_CAPACITY_MIN
    room_list = []
    for r in rooms:
        agg = per_room[r["id"]]
        util = _round1(agg["minutes"] / denom_min * 100.0) if denom_min else 0.0
        room_list.append({
            "room_id": r["id"],
            "name": r["name"],
            "capacity": r["capacity"],
            "booking_count": agg["count"],
            "total_minutes": agg["minutes"],
            "total_hours": _round1(agg["minutes"] / 60.0),
            "utilization": util,
            "usage_level": _usage_level(util, high_threshold, low_threshold),
        })
    room_list.sort(key=lambda x: (-x["utilization"], x["room_id"]))

    # ---- totals ----
    total_minutes = sum(b["end_min"] - b["start_min"] for b in active)
    n_active = len(active)
    n_cancelled = len(cancelled)
    n_total = n_active + n_cancelled
    if n_total > 0:
        cancel_rate = _round1(n_cancelled / n_total * 100.0)
    else:
        cancel_rate = 0.0
        # MF-04：空区间只保留一条语义完整的说明（不再与下方 "no active bookings" 重复）
        notes.append("no bookings in range; cancellation_rate defaults to 0.0")

    # ---- M5：最繁忙日期（并列取最早）----
    date_counts = {}
    for b in active:
        date_counts[b["date"]] = date_counts.get(b["date"], 0) + 1
    if date_counts:
        best_date = min(date_counts.items(), key=lambda kv: (-kv[1], kv[0]))
        busiest_date = {"date": best_date[0], "booking_count": best_date[1]}
    else:
        busiest_date = None
        # MF-04：仅当区间内确有记录但全为 cancelled 时才补此说明，避免与空区间说明重复
        if n_total > 0:
            notes.append("no active bookings in range")

    # ---- M6：最繁忙时段（按 (weekday, slot_start) 聚合，并列取最早 slot_start）----
    slot_counts = {}
    for b in active:
        wd = datetime.date.fromisoformat(b["date"]).weekday()
        for s in _expand_slots(b["start_min"], b["end_min"]):
            key = (wd, s)
            slot_counts[key] = slot_counts.get(key, 0) + 1
    if slot_counts:
        (wd, s), cnt = min(slot_counts.items(), key=lambda kv: (-kv[1], kv[0][1], kv[0][0]))
        busiest_slot = {
            "weekday": wd,
            "weekday_name": WEEKDAY_NAMES[wd],
            "start": _min_to_hhmm(s),
            "end": _min_to_hhmm(s + SLOT_MINUTES),
            "count": cnt,
        }
    else:
        busiest_slot = None

    # ---- M6（MF-02）：全局最繁忙时段（不分星期，§3.1 末句要求同时输出）----
    global_slot_counts = {}
    for b in active:
        for s in _expand_slots(b["start_min"], b["end_min"]):
            global_slot_counts[s] = global_slot_counts.get(s, 0) + 1
    if global_slot_counts:
        gs, gcnt = min(global_slot_counts.items(), key=lambda kv: (-kv[1], kv[0]))
        busiest_slot_global = {
            "start": _min_to_hhmm(gs),
            "end": _min_to_hhmm(gs + SLOT_MINUTES),
            "count": gcnt,
        }
    else:
        busiest_slot_global = None

    # ---- M9/M10：高/低使用房间 ----
    high_rooms = [r for r in room_list if r["utilization"] >= high_threshold]
    high_rooms.sort(key=lambda x: (-x["utilization"], x["room_id"]))
    # MF-01：区间内无 active 记录时，低使用房间返回空数组（无数据 ≠ 闲置，§2.3 原则4）
    if n_active == 0:
        low_rooms = []
    else:
        low_rooms = [r for r in room_list if r["utilization"] <= low_threshold]
        low_rooms.sort(key=lambda x: (x["utilization"], x["room_id"]))

    # ---- M11：分配建议（§3.2 确定性规则）----
    recommendations = []

    # 规则1（MF-09）：仅当高使用房间容量不足时才建议扩容。
    # D4 近似：系统未记录实际参会人数，用「房间容量」近似参会规模，
    # 以全部房间的平均容量作为组织典型会议规模代理；容量低于该代理视为容量不足。
    if high_rooms:
        avg_capacity = sum(r["capacity"] for r in room_list) / len(room_list) if room_list else 0.0
        for r in high_rooms:
            if r["capacity"] < avg_capacity:
                recommendations.append({
                    "code": "HIGH_USAGE",
                    "text": "%s 利用率达 %.1f%% 且容量（%d）低于平均会议规模（%.1f），"
                            "建议扩容或增设同类房间。" % (
                                r["name"], r["utilization"], r["capacity"], avg_capacity),
                    "evidence": {"room_id": r["room_id"], "utilization": r["utilization"],
                                 "capacity": r["capacity"], "avg_capacity": _round1(avg_capacity)},
                })

    # 规则2（MF-09）：聚合为一条「引导至低使用房间 X、Y」文案，而非每房一条。
    if low_rooms:
        names = "、".join(r["name"] for r in low_rooms)
        recommendations.append({
            "code": "LOW_UTILIZATION",
            "text": "建议将部分会议引导至低使用房间 %s。" % names,
            "evidence": {"rooms": [{"room_id": r["room_id"], "utilization": r["utilization"]}
                                   for r in low_rooms]},
        })

    # 规则3：整体利用率 < 30% → 房间总量充足。
    overall_denom = denom_min * len(rooms)
    overall_util = _round1(total_minutes / overall_denom * 100.0) if overall_denom else 0.0
    if overall_util < 30.0:
        recommendations.append({
            "code": "CAPACITY_SUFFICIENT",
            "text": "整体利用率 %.1f%%，当前房间总量充足，无需扩容。" % overall_util,
            "evidence": {"overall_utilization": overall_util},
        })

    # 规则4（MF-09）：取消率 > 30% 告警；否则补充正常态文案（§5 线框）。
    if n_total > 0:
        if cancel_rate > 30.0:
            recommendations.append({
                "code": "HIGH_CANCELLATION",
                "text": "取消率 %.1f%%，建议排查高频取消时段，考虑缩短默认预订时长。" % cancel_rate,
                "evidence": {"cancellation_rate": cancel_rate},
            })
        else:
            recommendations.append({
                "code": "NORMAL_CANCELLATION",
                "text": "取消率 %.1f%%，处于正常范围。" % cancel_rate,
                "evidence": {"cancellation_rate": cancel_rate},
            })

    return {
        "range": {"from": from_date, "to": to_date, "days": days},
        "totals": {
            "active_bookings": n_active,
            "cancelled_bookings": n_cancelled,
            "total_bookings": n_total,
            "total_duration_minutes": total_minutes,
            "total_duration_hours": _round1(total_minutes / 60.0),
            "cancellation_rate": cancel_rate,
        },
        "rooms": room_list,
        "busiest_date": busiest_date,
        "busiest_slot": busiest_slot,
        "busiest_slot_global": busiest_slot_global,
        "high_usage_rooms": [{"room_id": r["room_id"], "name": r["name"],
                              "utilization": r["utilization"]} for r in high_rooms],
        "low_usage_rooms": [{"room_id": r["room_id"], "name": r["name"],
                             "utilization": r["utilization"]} for r in low_rooms],
        "recommendations": recommendations,
        "notes": notes,
    }


# ---------- API 层（参数解析 + 缺省值）----------

def _first(qs, key):
    v = qs.get(key)
    if v is None:
        return None
    if isinstance(v, (list, tuple)):
        return v[0] if v else None
    return v


def dashboard_api(conn, qs, today=None):
    """解析查询参数并返回 (status, payload)。

    qs 为 dict（值可为 str 或 list，兼容 urllib.parse.parse_qs）。
    缺省范围按 §7 D1：to=今天，from=今天-29（30 天窗口）。
    校验失败抛 DashboardError（调用方转 {"error": ...}）。
    """
    today = today or datetime.date.today()
    to_date = _first(qs, "to") or today.isoformat()
    from_date = _first(qs, "from") or (today - datetime.timedelta(days=29)).isoformat()
    room_id = parse_room_id(_first(qs, "room_id"))
    return 200, get_dashboard(conn, from_date, to_date, room_id)
