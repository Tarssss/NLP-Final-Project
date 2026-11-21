"""Roomline shared booking service. Python standard library only."""
import argparse
from contextlib import closing
from datetime import date, datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
import sqlite3
from urllib.parse import urlparse
from uuid import uuid4

ROOMS = {"atlas", "cedar", "studio"}


def connect(path):
    db = sqlite3.connect(path, timeout=15, isolation_level=None)
    db.row_factory = sqlite3.Row
    return db


def initialise(path):
    with closing(connect(path)) as db:
        db.execute("""CREATE TABLE IF NOT EXISTS bookings (
          id TEXT PRIMARY KEY, room TEXT NOT NULL, date TEXT NOT NULL,
          start TEXT NOT NULL, end TEXT NOT NULL, title TEXT NOT NULL,
          status TEXT NOT NULL, createdAt TEXT NOT NULL, cancelledAt TEXT)""")
        db.execute("CREATE INDEX IF NOT EXISTS room_date ON bookings(room,date,status)")


def validate(item):
    for key in ("room", "date", "start", "end", "title"):
        if not isinstance(item.get(key), str):
            raise ValueError("Room, date, start, end and title are required strings.")
    if item["room"] not in ROOMS:
        raise ValueError("Unknown room.")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", item["date"]):
        raise ValueError("Invalid date.")
    date.fromisoformat(item["date"])
    if not all(re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", item[k]) for k in ("start", "end")):
        raise ValueError("Invalid time.")
    if item["start"] >= item["end"]:
        raise ValueError("End time must be later than start time.")
    if not 1 <= len(item["title"].strip()) <= 100:
        raise ValueError("Meeting title must contain 1 to 100 characters.")


class Handler(BaseHTTPRequestHandler):
    def send_json(self, status, data):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/api/bookings":
            with closing(connect(self.server.db_path)) as db:
                self.send_json(200, [dict(r) for r in db.execute("SELECT * FROM bookings ORDER BY date,start,id")])
        elif path in ("/", "/index.html"):
            body = (Path(__file__).parent / "index.html").read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)
        elif path == "/favicon.ico":
            self.send_response(204)
            self.end_headers()
        else:
            self.send_json(404, {"error": "Not found"})

    def do_POST(self):
        origin = self.headers.get("Origin")
        if origin and urlparse(origin).netloc != self.headers.get("Host"):
            return self.send_json(403, {"error": "Cross-origin writes are not accepted"})
        if self.headers.get_content_type() != "application/json":
            return self.send_json(415, {"error": "Use application/json"})
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 10000:
                raise ValueError("Request must contain 1 to 10000 bytes")
            item = json.loads(self.rfile.read(length))
            if not isinstance(item, dict):
                raise ValueError("Expected a JSON object")
            path = urlparse(self.path).path
            if path == "/api/bookings":
                validate(item)
                db = connect(self.server.db_path)
                try:
                    db.execute("BEGIN IMMEDIATE")
                    conflict = db.execute("SELECT id FROM bookings WHERE room=? AND date=? AND status='active' AND start < ? AND end > ?",
                                          (item["room"], item["date"], item["end"], item["start"])).fetchone()
                    if conflict:
                        db.rollback()
                        return self.send_json(409, {"error": "This room is already booked during that time. Choose another slot."})
                    row = {k: item[k] for k in ("room", "date", "start", "end", "title")}
                    row.update(id=uuid4().hex, title=row["title"].strip(), status="active",
                               createdAt=datetime.now(timezone.utc).isoformat(), cancelledAt=None)
                    db.execute("INSERT INTO bookings (id,room,date,start,end,title,status,createdAt,cancelledAt) VALUES (:id,:room,:date,:start,:end,:title,:status,:createdAt,:cancelledAt)", row)
                    db.commit()
                finally:
                    db.close()
                return self.send_json(201, row)
            match = re.fullmatch(r"/api/bookings/([0-9a-f]{32})/cancel", path)
            if match:
                with closing(connect(self.server.db_path)) as db:
                    result = db.execute("UPDATE bookings SET status='cancelled',cancelledAt=? WHERE id=? AND status='active'",
                                        (datetime.now(timezone.utc).isoformat(), match.group(1)))
                    if result.rowcount != 1:
                        return self.send_json(409, {"error": "Booking is missing or already cancelled"})
                return self.send_json(200, {"cancelled": match.group(1)})
            return self.send_json(404, {"error": "Not found"})
        except (ValueError, json.JSONDecodeError, UnicodeDecodeError) as exc:
            self.send_json(400, {"error": str(exc)})
        except sqlite3.Error:
            self.send_json(503, {"error": "Database is temporarily unavailable. Please retry."})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--db", type=Path, default=Path(__file__).with_name("bookings.sqlite3"))
    args = parser.parse_args()
    args.db.parent.mkdir(parents=True, exist_ok=True)
    initialise(args.db)
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    server.db_path = args.db
    print(f"Roomline at http://{args.host}:{server.server_port}; database={args.db}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
