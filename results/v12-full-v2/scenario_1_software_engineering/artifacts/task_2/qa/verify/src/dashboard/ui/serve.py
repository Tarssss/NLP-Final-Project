"""仪表盘 UI 服务：在既有预订系统 server.py 之上挂载 /api/dashboard 与仪表盘静态页。

设计原则（纯增量、零回归）：
  - 不修改 server.py / booking.py / db.py 正本；通过子类化 Handler 增加一个路由。
  - 静态目录指向本目录（src/dashboard/ui），不影响既有 static/ 前端。
  - 复用 dev 正本的 db / booking / server 与 src/dashboard/aggregation.py。

启动：
  python src/dashboard/ui/serve.py --port 8010
可选环境变量：
  DASHBOARD_DB  指定 SQLite 文件（默认 dev/booking.db），便于用演示库截图。
"""
import argparse
import os
import sys
from urllib.parse import urlparse, parse_qs

UI_DIR = os.path.dirname(os.path.abspath(__file__))
DEV_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(UI_DIR)))
sys.path.insert(0, DEV_ROOT)
sys.path.insert(0, os.path.join(DEV_ROOT, "src"))

import db  # noqa: E402
if os.environ.get("DASHBOARD_DB"):
    db.DB_PATH = os.environ["DASHBOARD_DB"]

from http.server import ThreadingHTTPServer  # noqa: E402
from server import Handler as BaseHandler, CONTENT_TYPES  # noqa: E402
from db import get_conn, init_db  # noqa: E402
from dashboard import aggregation  # noqa: E402


class Handler(BaseHandler):
    """在既有路由前插入 /api/dashboard，其余行为完全继承。"""

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/api/dashboard":
            qs = parse_qs(parsed.query)
            try:
                with get_conn() as conn:
                    status, payload = aggregation.dashboard_api(conn, qs)
                return self._send_json(status, payload)
            except aggregation.DashboardError as e:
                return self._send_error_json(e.status, e.message)
        return super().do_GET()

    def _serve_static(self, path):
        if path in ("/", ""):
            path = "/index.html"
        rel = path.lstrip("/")
        full = os.path.normpath(os.path.join(UI_DIR, rel))
        if not full.startswith(UI_DIR) or not os.path.isfile(full):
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
    ap = argparse.ArgumentParser(description="Dashboard UI server")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8010)
    args = ap.parse_args()

    init_db()
    httpd = ThreadingHTTPServer((args.host, args.port), Handler)
    print("Dashboard on http://%s:%d  (Ctrl+C to stop)" % (args.host, args.port))
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nshutting down")
        httpd.shutdown()


if __name__ == "__main__":
    main()
