"""Exercise the delivered booking service against a fresh database via two HTTP clients."""
from concurrent.futures import ThreadPoolExecutor
from http.server import ThreadingHTTPServer
import argparse
import importlib.util
import json
from pathlib import Path
import tempfile
import threading
from urllib.error import HTTPError
from urllib.request import Request, urlopen


def verify(app_dir: Path, browser_check=False):
    spec = importlib.util.spec_from_file_location("booking_delivery", app_dir / "server.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    checks = {}
    with tempfile.TemporaryDirectory() as tmp:
        db = Path(tmp) / "fresh.sqlite3"
        module.initialise(db)
        http = ThreadingHTTPServer(("127.0.0.1", 0), module.Handler)
        http.db_path = db
        thread = threading.Thread(target=http.serve_forever, daemon=True)
        thread.start()
        base = f"http://127.0.0.1:{http.server_port}"

        def request(path, data=None):
            req = Request(base+path, data=json.dumps(data).encode() if data is not None else None,
                          headers={"Content-Type":"application/json"})
            try:
                with urlopen(req, timeout=10) as res:
                    return res.status, json.load(res)
            except HTTPError as failure:
                return failure.code, json.load(failure)

        try:
            sample = {"room":"atlas","date":"2026-11-19","start":"10:00","end":"11:00","title":"Review"}
            barrier = threading.Barrier(2)
            def book(_):
                barrier.wait(timeout=5)
                return request("/api/bookings", sample)
            with ThreadPoolExecutor(2) as clients:
                responses = list(clients.map(book, range(2)))
            checks["competing_clients_one_winner"] = sorted(status for status, row in responses) == [201,409]
            key = next(row["id"] for status,row in responses if status == 201)
            checks["adjacent_interval_allowed"] = request("/api/bookings",dict(sample,start="11:00",end="11:45"))[0] == 201
            checks["other_room_allowed"] = request("/api/bookings",dict(sample,room="cedar"))[0] == 201
            checks["invalid_range_rejected"] = request("/api/bookings",dict(sample,end="09:45"))[0] == 400
            checks["cancellation_acknowledged"] = request(f"/api/bookings/{key}/cancel",{})[0] == 200
            checks["cancelled_time_reusable"] = request("/api/bookings",sample)[0] == 201
            rows = request("/api/bookings")[1]
            checks["cancelled_row_persisted"] = any(r["id"] == key and r["status"] == "cancelled" for r in rows)
            checks["three_active_one_cancelled"] = sum(r["status"] == "active" for r in rows) == 3 and len(rows) == 4
            if browser_check:
                checks.update(verify_dashboard(base))
        finally:
            http.shutdown()
            http.server_close()
            thread.join()
    if not all(checks.values()):
        raise RuntimeError(json.dumps(checks))
    return checks


def verify_dashboard(base):
    from playwright.sync_api import sync_playwright

    with sync_playwright() as browsers:
        browser = browsers.chromium.launch()
        page = browser.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(base)
        page.locator("#range-start").fill("2026-11-19")
        page.locator("#range-end").fill("2026-11-19")
        page.locator("#apply-range").click()
        page.wait_for_function("document.querySelector('#metric-count').textContent === '4'")
        def read(selector):
            return page.locator(selector).inner_text()
        checks = {
            "dashboard_active_bookings": read("#metric-active") == "3",
            "dashboard_hours_rounded": float(read("#metric-hours")) == 2.8,
            "dashboard_cancellation_rate": read("#metric-cancel") == "25.0%",
            "dashboard_compares_all_rooms": page.locator("#room-stats tr").count() == 3,
            "dashboard_busiest_day": "2026-11-19" in read("#day-chart"),
            "dashboard_displays_24_hours": page.locator("#hour-chart [role=img]").count() == 24,
        }
        page.locator("#room-metric").select_option("hours")
        checks["room_metric_switch"] = "h" in read("#room-chart")
        page.locator("#range-start").fill("2026-11-21")
        page.locator("#range-end").fill("2026-11-21")
        page.locator("#apply-range").click()
        checks["dashboard_empty_range"] = read("#metric-count") == "0" and float(read("#metric-hours")) == 0
        checks["browser_runtime_errors_absent"] = not errors
        browser.close()
    return checks


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("app", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--browser", action="store_true", help="Also exercise the Task 2 dashboard in Chromium")
    args = parser.parse_args()
    result = json.dumps(verify(args.app, args.browser), indent=2)
    if args.output:
        args.output.write_text(result, encoding="utf-8")
    print(result)

