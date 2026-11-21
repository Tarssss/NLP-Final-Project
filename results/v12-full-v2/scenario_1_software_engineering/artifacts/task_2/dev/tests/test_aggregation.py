"""仪表盘聚合单元测试（unittest，标准库）。

运行：python -m unittest discover -s tests -v
或：  python tests/test_aggregation.py

测试对象为 src/dashboard/aggregation.py 正本；使用内存 SQLite 构造确定性数据集，
逐条断言 docs/dashboard-spec.md §3 的指标口径（M1–M11）与 §4 契约。

--- 验收评审必改项修复后的测试更新（review/acceptance-review.md）---
  - MF-01：test_empty_range 断言 low_usage_rooms == [] 且无 LOW_UTILIZATION 建议。
  - MF-02：新增 test_busiest_slot_global 断言全局最繁忙时段字段。
  - MF-04：test_empty_range 断言 notes 仅一条。
  - MF-09：test_recommendations_low_utilization 断言聚合文案与正常态取消率文案；
          test_high_usage_recommendation 断言容量条件。
"""
import datetime
import os
import sqlite3
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))

from dashboard.aggregation import (  # noqa: E402
    DashboardError,
    get_dashboard,
    dashboard_api,
    parse_room_id,
)

SCHEMA = """
CREATE TABLE rooms (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    capacity INTEGER NOT NULL DEFAULT 0,
    location TEXT
);
CREATE TABLE bookings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    room_id INTEGER NOT NULL REFERENCES rooms(id),
    booker TEXT NOT NULL,
    date TEXT NOT NULL,
    start_min INTEGER NOT NULL,
    end_min INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'active',
    created_at TEXT NOT NULL
);
"""


def make_conn(bookings):
    """bookings: list of (room_id, date, start_min, end_min, status)."""
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    conn.executemany(
        "INSERT INTO rooms(name, capacity, location) VALUES (?, ?, ?)",
        [("会议室 A", 8, "3F"), ("会议室 B", 12, "3F")],
    )
    conn.executemany(
        "INSERT INTO bookings(room_id, booker, date, start_min, end_min, status, created_at) "
        "VALUES (?, 'u', ?, ?, ?, ?, '2026-11-01T00:00:00')",
        bookings,
    )
    conn.commit()
    return conn


class TestMetrics(unittest.TestCase):
    def setUp(self):
        # 固定数据集（区间 2026-11-02 ~ 2026-11-03，2 天）
        # 房间1: 11-02 09:00-10:00 active (60min), 11-03 09:00-10:00 active (60min)
        # 房间2: 11-02 10:00-11:00 active (60min), 11-02 10:00-10:30 cancelled
        self.conn = make_conn([
            (1, "2026-11-02", 540, 600, "active"),
            (1, "2026-11-03", 540, 600, "active"),
            (2, "2026-11-02", 600, 660, "active"),
            (2, "2026-11-02", 600, 630, "cancelled"),
        ])

    def test_totals_and_cancel_rate(self):
        r = get_dashboard(self.conn, "2026-11-02", "2026-11-03")
        t = r["totals"]
        self.assertEqual(t["active_bookings"], 3)
        self.assertEqual(t["cancelled_bookings"], 1)
        self.assertEqual(t["total_bookings"], 4)
        self.assertEqual(t["total_duration_minutes"], 180)
        self.assertEqual(t["total_duration_hours"], 3.0)
        # 取消率 = 1/4 = 25.0
        self.assertEqual(t["cancellation_rate"], 25.0)

    def test_range_days(self):
        r = get_dashboard(self.conn, "2026-11-02", "2026-11-03")
        self.assertEqual(r["range"], {"from": "2026-11-02", "to": "2026-11-03", "days": 2})

    def test_per_room_frequency_and_duration(self):
        r = get_dashboard(self.conn, "2026-11-02", "2026-11-03")
        by_id = {x["room_id"]: x for x in r["rooms"]}
        self.assertEqual(by_id[1]["booking_count"], 2)
        self.assertEqual(by_id[1]["total_minutes"], 120)
        self.assertEqual(by_id[1]["total_hours"], 2.0)
        self.assertEqual(by_id[2]["booking_count"], 1)
        self.assertEqual(by_id[2]["total_minutes"], 60)

    def test_utilization(self):
        # 房间1: 120 / (2*720) = 8.333 -> 8.3
        r = get_dashboard(self.conn, "2026-11-02", "2026-11-03")
        by_id = {x["room_id"]: x for x in r["rooms"]}
        self.assertEqual(by_id[1]["utilization"], 8.3)
        # 房间2: 60/1440 = 4.166 -> 4.2
        self.assertEqual(by_id[2]["utilization"], 4.2)

    def test_usage_level_thresholds(self):
        r = get_dashboard(self.conn, "2026-11-02", "2026-11-03")
        by_id = {x["room_id"]: x for x in r["rooms"]}
        self.assertEqual(by_id[1]["usage_level"], "low")   # 8.3 <= 20
        self.assertEqual(by_id[2]["usage_level"], "low")

    def test_busiest_date_tie_earliest(self):
        # 11-02 有 2 条 active，11-03 有 1 条 -> 11-02
        r = get_dashboard(self.conn, "2026-11-02", "2026-11-03")
        self.assertEqual(r["busiest_date"], {"date": "2026-11-02", "booking_count": 2})

    def test_busiest_slot(self):
        # 11-02 是周一(weekday=0)。09:00-10:00 覆盖 540,570；10:00-11:00 覆盖 600,630
        # 每个 slot 命中 1 次，并列取最早 slot_start=540 (09:00)
        r = get_dashboard(self.conn, "2026-11-02", "2026-11-03")
        bs = r["busiest_slot"]
        self.assertEqual(bs["weekday"], 0)
        self.assertEqual(bs["weekday_name"], "周一")
        self.assertEqual(bs["start"], "09:00")
        self.assertEqual(bs["end"], "09:30")
        self.assertEqual(bs["count"], 1)

    def test_busiest_slot_global(self):
        # MF-02：全局口径（不分星期）。540(09:00) 命中 2 次（11-02 与 11-03 各一条 09:00-10:00），
        # 其余 slot 各 1 次 -> 全局最繁忙 09:00-09:30，count=2。
        r = get_dashboard(self.conn, "2026-11-02", "2026-11-03")
        g = r["busiest_slot_global"]
        self.assertEqual(g["start"], "09:00")
        self.assertEqual(g["end"], "09:30")
        self.assertEqual(g["count"], 2)

    def test_room_filter(self):
        r = get_dashboard(self.conn, "2026-11-02", "2026-11-03", room_id=1)
        self.assertEqual(len(r["rooms"]), 1)
        self.assertEqual(r["rooms"][0]["room_id"], 1)
        self.assertEqual(r["totals"]["active_bookings"], 2)
        self.assertEqual(r["totals"]["cancelled_bookings"], 0)

    def test_room_not_found(self):
        with self.assertRaises(DashboardError) as cm:
            get_dashboard(self.conn, "2026-11-02", "2026-11-03", room_id=999)
        self.assertEqual(cm.exception.status, 404)
        self.assertEqual(cm.exception.message, "room not found")

    def test_from_after_to(self):
        with self.assertRaises(DashboardError) as cm:
            get_dashboard(self.conn, "2026-11-03", "2026-11-02")
        self.assertEqual(cm.exception.status, 400)
        self.assertEqual(cm.exception.message, "from must not be after to")

    def test_bad_date(self):
        with self.assertRaises(DashboardError) as cm:
            get_dashboard(self.conn, "2026/11/02", "2026-11-03")
        self.assertEqual(cm.exception.status, 400)
        self.assertEqual(cm.exception.message, "date must be YYYY-MM-DD")

    def test_empty_range(self):
        # MF-01：区间内无 active 记录时，低使用房间返回空数组（无数据 ≠ 闲置）。
        r = get_dashboard(self.conn, "2026-12-01", "2026-12-05")
        self.assertEqual(r["totals"]["active_bookings"], 0)
        self.assertEqual(r["totals"]["cancellation_rate"], 0.0)
        self.assertIsNone(r["busiest_date"])
        self.assertIsNone(r["busiest_slot"])
        self.assertIsNone(r["busiest_slot_global"])
        self.assertEqual(r["high_usage_rooms"], [])
        self.assertEqual(r["low_usage_rooms"], [])
        # MF-01：空区间不得输出 LOW_UTILIZATION 建议
        self.assertNotIn("LOW_UTILIZATION", [x["code"] for x in r["recommendations"]])
        # MF-04：空区间 notes 只保留一条语义完整说明
        self.assertEqual(len(r["notes"]), 1)
        self.assertIn("no bookings in range", r["notes"][0])

    def test_recommendations_low_utilization(self):
        r = get_dashboard(self.conn, "2026-11-02", "2026-11-03")
        codes = [x["code"] for x in r["recommendations"]]
        self.assertIn("LOW_UTILIZATION", codes)
        self.assertIn("CAPACITY_SUFFICIENT", codes)  # overall < 30%
        # MF-09：低使用建议聚合为一条，文案含「引导至低使用房间」
        low_recs = [x for x in r["recommendations"] if x["code"] == "LOW_UTILIZATION"]
        self.assertEqual(len(low_recs), 1)
        self.assertIn("引导至低使用房间", low_recs[0]["text"])
        # MF-09：取消率 25% <= 30% -> 正常态文案
        self.assertIn("NORMAL_CANCELLATION", codes)
        for rec in r["recommendations"]:
            self.assertIn("evidence", rec)

    def test_high_usage_recommendation(self):
        # 构造高利用率：单日单房 720 分钟 = 100%
        conn = make_conn([(1, "2026-11-02", 480, 1200, "active")])
        r = get_dashboard(conn, "2026-11-02", "2026-11-02")
        by_id = {x["room_id"]: x for x in r["rooms"]}
        self.assertEqual(by_id[1]["utilization"], 100.0)
        self.assertEqual(by_id[1]["usage_level"], "high")
        # MF-09：房间1 容量 8 < 平均容量 10 -> 触发 HIGH_USAGE
        self.assertIn("HIGH_USAGE", [x["code"] for x in r["recommendations"]])

    def test_high_usage_no_recommendation_when_capacity_sufficient(self):
        # MF-09：高使用房间容量 >= 平均容量时不建议扩容。
        # 房间1 容量 8、房间2 容量 12，平均 10；令房间2 高使用（容量 12 >= 10）-> 无 HIGH_USAGE。
        conn = make_conn([(2, "2026-11-02", 480, 1200, "active")])
        r = get_dashboard(conn, "2026-11-02", "2026-11-02")
        by_id = {x["room_id"]: x for x in r["rooms"]}
        self.assertEqual(by_id[2]["usage_level"], "high")
        self.assertNotIn("HIGH_USAGE", [x["code"] for x in r["recommendations"]])

    def test_high_cancellation_recommendation(self):
        conn = make_conn([
            (1, "2026-11-02", 540, 600, "active"),
            (1, "2026-11-02", 600, 660, "cancelled"),
            (1, "2026-11-02", 660, 720, "cancelled"),
        ])
        r = get_dashboard(conn, "2026-11-02", "2026-11-02")
        self.assertEqual(r["totals"]["cancellation_rate"], 66.7)
        self.assertIn("HIGH_CANCELLATION", [x["code"] for x in r["recommendations"]])


class TestApiLayer(unittest.TestCase):
    def setUp(self):
        self.conn = make_conn([(1, "2026-11-02", 540, 600, "active")])

    def test_default_range_30_days(self):
        today = datetime.date(2026, 11, 30)
        status, payload = dashboard_api(self.conn, {}, today=today)
        self.assertEqual(status, 200)
        self.assertEqual(payload["range"]["from"], "2026-11-01")
        self.assertEqual(payload["range"]["to"], "2026-11-30")
        self.assertEqual(payload["range"]["days"], 30)

    def test_explicit_params(self):
        status, payload = dashboard_api(
            self.conn, {"from": "2026-11-02", "to": "2026-11-02", "room_id": "1"})
        self.assertEqual(status, 200)
        self.assertEqual(payload["totals"]["active_bookings"], 1)

    def test_room_id_non_integer(self):
        with self.assertRaises(DashboardError) as cm:
            dashboard_api(self.conn, {"room_id": "abc"})
        self.assertEqual(cm.exception.status, 400)
        self.assertEqual(cm.exception.message, "room_id must be an integer")

    def test_parse_room_id_bool_rejected(self):
        with self.assertRaises(DashboardError):
            parse_room_id(True)

    def test_parse_room_id_none(self):
        self.assertIsNone(parse_room_id(None))
        self.assertIsNone(parse_room_id(""))


if __name__ == "__main__":
    unittest.main(verbosity=2)
