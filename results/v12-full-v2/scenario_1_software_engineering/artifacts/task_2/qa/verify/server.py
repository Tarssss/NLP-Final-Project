"""会议室预订系统 — HTTP 服务与 API 路由。

设计依据：design.md 第 4.1 节（标准库 http.server）、第 5 章 API 契约。
启动：python server.py [--host 127.0.0.1] [--port 8000]
"""
import argparse
import json
import os
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

import booking
from booking import ApiError
from db import get_conn, init_db

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, "static")

CONTENT_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".png": "image/png",
    ".ico": "image/x-icon",
}

BOOKING_ID_RE = re.compile(r"^/api/bookings/(\d+)$")


class Handler(BaseHTTPRequestHandler):
    server_version = "MeetingRoomBooking/1.0"

    # ---------- 工具 ----------
    def _send_json(self, status, obj):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_error_json(self, status, message):
        self._send_json(status, {"error": message})

    def _read_json(self):
        length = int(self.headers.get("Content-Length") or 0)
        if length == 0:
            return {}
        raw = self.rfile.read(length)
        try:
            return json.loads(raw.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            raise ApiError(400, "request body must be valid JSON")

    def log_message(self, fmt, *args):
        print("[%s] %s" % (self.log_date_time_string(), fmt % args))

    # ---------- 路由 ----------
    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        qs = parse_qs(parsed.query)
        try:
            if path == "/api/rooms":
                with get_conn() as conn:
                    return self._send_json(200, {"rooms": booking.list_rooms(conn)})
            if path == "/api/availability":
                date = (qs.get("date") or [None])[0]
                if not date:
                    raise ApiError(400, "date query parameter is required")
                room_id = (qs.get("room_id") or [None])[0]
                room_id = int(room_id) if room_id else None
                with get_conn() as conn:
                    return self._send_json(200, booking.get_availability(conn, date, room_id))
            if path == "/api/bookings":
                date = (qs.get("date") or [None])[0]
                booker = (qs.get("booker") or [None])[0]
                with get_conn() as conn:
                    return self._send_json(200, {"bookings": booking.list_bookings(conn, date, booker)})
            if path.startswith("/api/"):
                return self._send_error_json(404, "unknown endpoint")
            return self._serve_static(path)
        except ApiError as e:
            return self._send_error_json(e.status, e.message)
        except ValueError:
            return self._send_error_json(400, "invalid query parameter")

    def do_POST(self):
        parsed = urlparse(self.path)
        if parsed.path != "/api/bookings":
            return self._send_error_json(404, "unknown endpoint")
        try:
            payload = self._read_json()
            with get_conn() as conn:
                created = booking.create_booking(conn, payload)
            return self._send_json(201, created)
        except ApiError as e:
            return self._send_error_json(e.status, e.message)

    def do_DELETE(self):
        parsed = urlparse(self.path)
        m = BOOKING_ID_RE.match(parsed.path)
        if not m:
            return self._send_error_json(404, "unknown endpoint")
        try:
            with get_conn() as conn:
                result = booking.cancel_booking(conn, int(m.group(1)))
            return self._send_json(200, result)
        except ApiError as e:
            return self._send_error_json(e.status, e.message)

    # ---------- 静态文件 ----------
    def _serve_static(self, path):
        if path in ("/", ""):
            path = "/index.html"
        rel = path.lstrip("/")
        full = os.path.normpath(os.path.join(STATIC_DIR, rel))
        if not full.startswith(STATIC_DIR) or not os.path.isfile(full):
            return self._send_error_json(404, "not found")
        ext = os.path.splitext(full)[1].lower()
        with open(full, "rb") as f:
            body = f.read()
        self.send_response(200)
        self.send_header("Content-Type", CONTENT_TYPES.get(ext, "application/octet-stream"))
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def main():
    ap = argparse.ArgumentParser(description="Meeting room booking server")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8000)
    args = ap.parse_args()

    init_db()
    httpd = ThreadingHTTPServer((args.host, args.port), Handler)
    print("Serving on http://%s:%d  (Ctrl+C to stop)" % (args.host, args.port))
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nshutting down")
        httpd.shutdown()


if __name__ == "__main__":
    main()
