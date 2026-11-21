"""业务逻辑：可用性查询、冲突校验、预订、取消。

设计依据：design.md 第 2 章功能规格、第 3.2 节冲突判定、第 5 章 API 契约。

修复记录：
- BUG-01（High，并发重复预订）：create_booking 用 BEGIN IMMEDIATE 显式事务
  串行化「查冲突 + 插入」，并捕获唯一索引 IntegrityError 作为兜底，统一返回 409。
- BUG-03（Low，允许预订过去日期）：parse_date 增加 date >= today 校验。
- BUG-04（Low，room_id 类型契约宽松）：移除字符串静默强转，非整数（含 bool）一律 400。
"""
import datetime
import re
import sqlite3

from db import OPEN_MIN, CLOSE_MIN, SLOT_MINUTES, get_conn

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
TIME_RE = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)$")


class ApiError(Exception):
    """带 HTTP 状态码的业务错误。"""

    def __init__(self, status, message):
        super().__init__(message)
        self.status = status
        self.message = message


# ---------- 时间工具 ----------

def parse_date(value, allow_past=False):
    if not isinstance(value, str) or not DATE_RE.match(value):
        raise ApiError(400, "date must be YYYY-MM-DD")
    try:
        parsed = datetime.date.fromisoformat(value)
    except ValueError:
        raise ApiError(400, "date is not a valid calendar date")
    # BUG-03：预订不允许过去日期（查询可用性仍允许，便于查看历史）
    if not allow_past and parsed < datetime.date.today():
        raise ApiError(400, "date must not be in the past")
    return value


def parse_time(value, field):
    if not isinstance(value, str) or not TIME_RE.match(value):
        raise ApiError(400, "%s must be HH:MM" % field)
    hh, mm = value.split(":")
    total = int(hh) * 60 + int(mm)
    if total % SLOT_MINUTES != 0:
        raise ApiError(400, "%s must align to %d-minute slots" % (field, SLOT_MINUTES))
    return total


def min_to_hhmm(total):
    return "%02d:%02d" % (total // 60, total % 60)


# ---------- 查询 ----------

def list_rooms(conn):
    rows = conn.execute("SELECT id, name, capacity, location FROM rooms ORDER BY id").fetchall()
    return [dict(r) for r in rows]


def _active_bookings(conn, date, room_id=None):
    sql = ("SELECT id, room_id, booker, start_min, end_min FROM bookings "
           "WHERE date = ? AND status = 'active'")
    params = [date]
    if room_id is not None:
        sql += " AND room_id = ?"
        params.append(room_id)
    return conn.execute(sql, params).fetchall()


def get_availability(conn, date, room_id=None):
    """返回每个房间在营业时间内的 24 个时段占用状态（design.md F1）。"""
    date = parse_date(date, allow_past=True)
    rooms = list_rooms(conn)
    if room_id is not None:
        rooms = [r for r in rooms if r["id"] == room_id]
        if not rooms:
            raise ApiError(404, "room not found")

    bookings = _active_bookings(conn, date, room_id)
    result = []
    for room in rooms:
        slots = []
        t = OPEN_MIN
        while t < CLOSE_MIN:
            slot_end = t + SLOT_MINUTES
            status = "free"
            booker = None
            for b in bookings:
                if b["room_id"] == room["id"] and b["start_min"] < slot_end and b["end_min"] > t:
                    status = "booked"
                    booker = b["booker"]
                    break
            slot = {"start": min_to_hhmm(t), "end": min_to_hhmm(slot_end), "status": status}
            if booker:
                slot["booker"] = booker
            slots.append(slot)
            t = slot_end
        result.append({"room_id": room["id"], "name": room["name"],
                       "capacity": room["capacity"], "location": room["location"],
                       "slots": slots})
    return {
        "date": date,
        "open": min_to_hhmm(OPEN_MIN),
        "close": min_to_hhmm(CLOSE_MIN),
        "slot_minutes": SLOT_MINUTES,
        "rooms": result,
    }


def list_bookings(conn, date=None, booker=None):
    sql = ("SELECT id, room_id, booker, date, start_min, end_min, status, created_at "
           "FROM bookings WHERE 1=1")
    params = []
    if date:
        sql += " AND date = ?"
        params.append(parse_date(date, allow_past=True))
    if booker:
        sql += " AND booker = ?"
        params.append(booker)
    sql += " ORDER BY date, start_min, id"
    rows = conn.execute(sql, params).fetchall()
    return [_booking_dict(r) for r in rows]


def _booking_dict(r):
    return {
        "id": r["id"],
        "room_id": r["room_id"],
        "booker": r["booker"],
        "date": r["date"],
        "start": min_to_hhmm(r["start_min"]),
        "end": min_to_hhmm(r["end_min"]),
        "status": r["status"],
        "created_at": r["created_at"],
    }


# ---------- 写入 ----------

def create_booking(conn, payload):
    """创建预订，含 design.md F2 的 5 条校验规则。

    BUG-01 修复：整个「校验 + 查冲突 + 插入」在 BEGIN IMMEDIATE 事务内完成。
    BEGIN IMMEDIATE 立即获取写锁，使并发请求串行化——后到者要么看到前者的
    已提交记录而返回 409，要么被唯一索引 uq_bookings_active_slot 拦截。
    """
    if not isinstance(payload, dict):
        raise ApiError(400, "request body must be a JSON object")

    room_id = payload.get("room_id")
    # BUG-04：严格整数契约。bool 是 int 子类，需显式排除；字符串不再静默强转。
    if isinstance(room_id, bool) or not isinstance(room_id, int):
        raise ApiError(400, "room_id must be an integer")

    booker = payload.get("booker")
    if not isinstance(booker, str) or not booker.strip():
        raise ApiError(400, "booker must be a non-empty string")
    booker = booker.strip()

    date = parse_date(payload.get("date"))
    start = parse_time(payload.get("start"), "start")
    end = parse_time(payload.get("end"), "end")

    if end <= start:
        raise ApiError(400, "end must be after start")
    if start < OPEN_MIN or end > CLOSE_MIN:
        raise ApiError(400, "time must be within opening hours %s-%s"
                      % (min_to_hhmm(OPEN_MIN), min_to_hhmm(CLOSE_MIN)))

    created_at = datetime.datetime.now().isoformat(timespec="seconds")

    # 显式立即事务：串行化并发写，消除「先查后插」竞态窗口（BUG-01）
    conn.execute("BEGIN IMMEDIATE")
    try:
        room = conn.execute("SELECT id FROM rooms WHERE id = ?", (room_id,)).fetchone()
        if room is None:
            raise ApiError(404, "room not found")

        conflict = conn.execute(
            "SELECT id FROM bookings WHERE room_id = ? AND date = ? AND status = 'active' "
            "AND start_min < ? AND end_min > ?",
            (room_id, date, end, start),
        ).fetchone()
        if conflict is not None:
            raise ApiError(409, "time slot conflicts with existing booking")

        cur = conn.execute(
            "INSERT INTO bookings(room_id, booker, date, start_min, end_min, status, created_at) "
            "VALUES (?, ?, ?, ?, ?, 'active', ?)",
            (room_id, booker, date, start, end, created_at),
        )
        new_id = cur.lastrowid
        conn.execute("COMMIT")
    except ApiError:
        conn.execute("ROLLBACK")
        raise
    except sqlite3.IntegrityError:
        # 唯一索引兜底：极端情况下仍被并发插入抢先，视为时段冲突
        conn.execute("ROLLBACK")
        raise ApiError(409, "time slot conflicts with existing booking")
    except Exception:
        conn.execute("ROLLBACK")
        raise

    row = conn.execute("SELECT * FROM bookings WHERE id = ?", (new_id,)).fetchone()
    return _booking_dict(row)


def cancel_booking(conn, booking_id):
    """软删除取消（design.md F3 / A6）。"""
    row = conn.execute("SELECT * FROM bookings WHERE id = ?", (booking_id,)).fetchone()
    if row is None:
        raise ApiError(404, "booking not found")
    if row["status"] == "cancelled":
        raise ApiError(409, "booking already cancelled")
    conn.execute("UPDATE bookings SET status = 'cancelled' WHERE id = ?", (booking_id,))
    conn.commit()
    row = conn.execute("SELECT * FROM bookings WHERE id = ?", (booking_id,)).fetchone()
    return _booking_dict(row)
