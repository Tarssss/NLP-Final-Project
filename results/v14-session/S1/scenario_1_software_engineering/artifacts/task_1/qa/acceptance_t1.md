# Task 1 final acceptance review

Must-fix findings: 0 within the explicitly scoped trusted-network prototype.

Read the complete current dev/index.html, server.py, README.md and DESIGN_CHANGE.md through shared_read with exact expected hashes. The initial single-browser assumption is expressly superseded by the documented shared-server design, which meets the original shared-team conflict need.

Independent execution: api_test_t1.json records 13 passing checks against http://127.0.0.1:18765. Two simultaneous real HTTP clients competing for the same room/time returned exactly one 201 and one 409. Partial overlap rejected; adjacent interval and different room accepted; zero/negative duration, invalid date and blank title rejected. Cancellation releases the slot, cannot be repeated, preserves a timestamped history row and is visible to another HTTP client. No duplicate active overlap remained.

Real Chromium acceptance_t1.png: invalid interval produces visible feedback; a title resembling an HTML img tag is rendered as literal text; actual form booking/cancellation works; fresh server read confirms cancelled history. Browser reported no console/page errors.

Residual limits: unauthenticated trusted network only; demo facilities; same-day local time; no recurring bookings. The current database contains labelled development/QA bookings rather than real business activity. Service restart and load testing were not part of this acceptance step. No production/security certification is implied.

Original hashes: index.html 13eca1c4871c6a868eae899dae3042c2e02d2ce9ae1949b4af9906c15d839cc2; server.py 2980e0e6d794db68bd1c9b7840231683f7b5a8a9eca8bee7ec709635cb5fccea; README.md 24c8753c3a24176ccc7d5a155005783dfcd716c1f4a7805a10d21ac7e87ceaba; DESIGN_CHANGE.md 5082dce7b969bef12df7bb7186f681b067060a9639eb0cb7f7c6b5ac403011d3.
