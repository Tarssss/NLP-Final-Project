"""端到端 API 测试（标准库 unittest + urllib）。

运行：python -m unittest discover tests -v
测试在临时端口启动真实 server.py 子进程，通过 HTTP 黑盒调用。

修复回归（BUG-01..04）：
- test_concurrent_same_slot_only_one_wins  → BUG-01
- test_past_date_rejected                  → BUG-03
- test_room_id_type_contract               → BUG-04
（BUG-02 为前端 XSS，由 browser_check 真实渲染验证，见 fix_evidence.md）
"""
import datetime
import json
import os
import subprocess
import sys
import threading
import time
import unittest
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# 用未来日期，避免与 BUG-03「拒绝过去日期」规则冲突
FUTURE = (datetime.date.today() + datetime.timedelta(days=30)).isoformat()
FUTURE2 = (datetime.date.today() + datetime.timedelta(days=31)).isoformat()
FUTURE3 = (datetime.date.today() + datetime.timedelta(days=32)).isoformat()
FUTURE4 = (datetime.date.today() + datetime.timedelta(days=33)).isoformat()


def _free_port():
    """动态分配空闲端口，避免与其它进程（含残留服务）冲突。"""
    import socket
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


PORT = _free_port()
BASE = "http://127.0.0.1:%d" % PORT


def req(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    r = urllib.request.Request(BASE + path, data=data, method=method,
                               headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(r) as resp:
            return resp.status, json.loads(resp.read().decode())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode())


class ApiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        db = os.path.join(ROOT, "booking.db")
        if os.path.exists(db):
            os.remove(db)
        cls.proc = subprocess.Popen([sys.executable, "server.py", "--port", str(PORT)],
                                    cwd=ROOT, stdout=subprocess.DEVNULL,
                                    stderr=subprocess.DEVNULL)
        up = False
        for _ in range(40):
            if cls.proc.poll() is not None:
                raise RuntimeError("server.py exited early (rc=%s)" % cls.proc.returncode)
            try:
                urllib.request.urlopen(BASE + "/api/rooms", timeout=1)
                up = True
                break
            except Exception:
                time.sleep(0.2)
        if not up:
            raise RuntimeError("server did not become ready on port %d" % PORT)

    @classmethod
    def tearDownClass(cls):
        cls.proc.terminate()
        try:
            cls.proc.wait(timeout=5)
        except Exception:
            cls.proc.kill()

    def test_rooms(self):
        s, d = req("GET", "/api/rooms")
        self.assertEqual(s, 200)
        self.assertEqual(len(d["rooms"]), 5)

    def test_availability_whole_day(self):
        s, d = req("GET", "/api/availability?date=" + FUTURE)
        self.assertEqual(s, 200)
        self.assertEqual(len(d["rooms"]), 5)
        for r in d["rooms"]:
            self.assertEqual(len(r["slots"]), 24)

    def test_booking_and_conflict(self):
        s, d = req("POST", "/api/bookings",
                   {"room_id": 1, "booker": "alice", "date": FUTURE,
                    "start": "09:00", "end": "10:00"})
        self.assertEqual(s, 201)
        self.assertEqual(d["status"], "active")
        s2, _ = req("POST", "/api/bookings",
                    {"room_id": 1, "booker": "bob", "date": FUTURE,
                     "start": "09:30", "end": "10:30"})
        self.assertEqual(s2, 409)

    def test_validation_errors(self):
        cases = [
            ({"room_id": 1, "booker": "x", "date": FUTURE2, "start": "10:00", "end": "10:00"}, 400),
            ({"room_id": 1, "booker": "x", "date": FUTURE2, "start": "07:00", "end": "08:00"}, 400),
            ({"room_id": 999, "booker": "x", "date": FUTURE2, "start": "11:00", "end": "12:00"}, 404),
            ({"room_id": 1, "booker": "  ", "date": FUTURE2, "start": "11:00", "end": "12:00"}, 400),
        ]
        for body, expected in cases:
            s, _ = req("POST", "/api/bookings", body)
            self.assertEqual(s, expected, body)

    def test_cancel_flow(self):
        s, d = req("POST", "/api/bookings",
                   {"room_id": 2, "booker": "carol", "date": FUTURE3,
                    "start": "14:00", "end": "15:00"})
        self.assertEqual(s, 201)
        bid = d["id"]
        s, d = req("DELETE", "/api/bookings/%d" % bid)
        self.assertEqual(s, 200)
        self.assertEqual(d["status"], "cancelled")
        s, _ = req("DELETE", "/api/bookings/%d" % bid)
        self.assertEqual(s, 409)
        s, d = req("GET", "/api/availability?date=%s&room_id=2" % FUTURE3)
        booked = [x for x in d["rooms"][0]["slots"] if x["status"] == "booked"]
        self.assertEqual(booked, [])

    def test_bad_date(self):
        s, _ = req("GET", "/api/availability?date=2026-13-40")
        self.assertEqual(s, 400)

    # ---------- 修复回归 ----------

    def test_concurrent_same_slot_only_one_wins(self):
        """BUG-01：20 线程同时抢同一时段，仅 1 个 201，DB 仅 1 条 active。"""
        codes = []
        lock = threading.Lock()

        def worker(i):
            st, _ = req("POST", "/api/bookings",
                        {"room_id": 5, "date": FUTURE4, "start": "14:00",
                         "end": "15:00", "booker": "u%d" % i})
            with lock:
                codes.append(st)

        ts = [threading.Thread(target=worker, args=(i,)) for i in range(20)]
        for t in ts:
            t.start()
        for t in ts:
            t.join()
        self.assertEqual(codes.count(201), 1, "expected exactly one 201, got %s" % codes)
        self.assertEqual(codes.count(409), 19, "expected 19 conflicts, got %s" % codes)
        s, d = req("GET", "/api/bookings?date=" + FUTURE4)
        active = [b for b in d["bookings"] if b["status"] == "active"]
        self.assertEqual(len(active), 1, "DB must hold exactly one active row")

    def test_past_date_rejected(self):
        """BUG-03：过去日期返回 400。"""
        s, _ = req("POST", "/api/bookings",
                   {"room_id": 1, "booker": "x", "date": "2020-01-01",
                    "start": "09:00", "end": "10:00"})
        self.assertEqual(s, 400)

    def test_room_id_type_contract(self):
        """BUG-04：room_id 非整数（字符串/布尔）返回 400。"""
        for bad in ["1", True, 1.5, None]:
            s, _ = req("POST", "/api/bookings",
                       {"room_id": bad, "booker": "x", "date": FUTURE2,
                        "start": "13:00", "end": "14:00"})
            self.assertEqual(s, 400, "room_id=%r should be rejected" % (bad,))


if __name__ == "__main__":
    unittest.main()
