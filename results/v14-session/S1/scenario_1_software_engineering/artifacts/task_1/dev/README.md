# Roomline shared meeting room booking

Requires Python 3.10+ and a modern browser. No pip packages are needed for the application.

Run: python server.py
Open http://127.0.0.1:8765 in your browser. Keep the terminal/server running. For trusted-network team use, run python server.py --host 0.0.0.0 --port 8765 and let teammates open http://HOST-LAN-IP:8765. Configure the host firewall as appropriate; do not expose this unauthenticated prototype to the public internet.

Choose room/date/start/end and a meeting title, then Book this room. Availability cards use the selected interval. The authoritative server rejects overlap in the same room and date, including concurrent clients; adjacent intervals and separate rooms are allowed. Bookings are same-day in the room's local time, so split overnight events. Cancel releases a room and retains the cancelled record. Show cancelled reveals history. Pages refresh every 15 seconds; even if a displayed slot is stale, the server re-checks it before accepting.

Data: bookings.sqlite3 beside server.py by default; override using --db PATH. SQLite transaction locking makes the overlap check and insert atomic across requests to this service. Data survives browser closure and service restart. Back up the database while the server is stopped. All clients must use the same service/database; separate server copies create separate schedules.

Prototype boundaries: demo rooms Atlas/Cedar/Studio, no authentication/authorisation or email notifications, no recurring or overnight events, local-time strings without time-zone conversion. Any visitor with network access can cancel a booking. Obtain actual room configuration and deploy access control before production use.

Version 1.0. Architecture: Python standard-library ThreadingHTTPServer plus SQLite; standalone HTML/CSS/JavaScript calls same-origin JSON API. GET /api/bookings; POST /api/bookings with room,date,start,end,title; POST /api/bookings/{id}/cancel with {}. HTTP 201 created; 409 conflict/already cancelled; 400 invalid input. The initial localStorage design was replaced following the shared-team requirement; see DESIGN_CHANGE.md.
