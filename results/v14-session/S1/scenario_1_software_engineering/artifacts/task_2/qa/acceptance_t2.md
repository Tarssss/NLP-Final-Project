# Task 2 QA acceptance

Decision: PASS for functional trusted-network prototype. No open must-fix functional finding in this acceptance. This is not approval for unrestricted production deployment.

## Canonical versions verified
- dev/index.html SHA-256 38eabfd74abe81faafb7d91c1e38459b6d53be899ae11c85fda4e0a10f183680
- dev/server.py SHA-256 7df30850153f9a78395a00305b0479b01c3838e214c737b843f0f0b6cf2bf2ad
- dev/README.md SHA-256 ba33862c53b644cb99e15ff0cd833b179c434807fb0397089c4617403b0f0a45
- dev/DESIGN_CHANGE.md SHA-256 b841029ead39ee8464e90665fc9564f6a1afb165eee82a7569af358cfd0a5705
Shared reads and server import explicitly checked those expected hashes. Changes remain with dev as source owner.

## Actual Chromium acceptance
Evidence: acceptance_t2.png, browser_check title `Dashboard QA PASS 15 actual-record checks`, zero console errors. Assertions ran against the actual localhost service and its persistent SQLite data, not a separate chart fixture.
1. Inclusive scheduled-date filter on 2026-11-21: 4 bookings, 3 active.
2. Active reserved duration: 180 minutes.
3. Cancellation rate: 1/4 = 25%.
4. Three room rows rendered.
5. Unused Studio included with zero hours.
6. Hour overlap allocation: 09:00 bucket 120 minutes and 10:00 bucket 60 minutes.
7. Count selector renders Atlas 3.0.
8. Hours selector renders Atlas 2.0 h.
9. Empty date range yields zero counts, minutes and cancellation rate.
10. Empty rendering contains no NaN.
11. Reversed date range shows a validation message.
12. A real Studio booking for 2026-11-24 09:30-10:15 yields 45 reserved minutes.
13. That booking splits into 30 minutes at hour 09 and 15 at hour 10.
14. Real cancellation updates selected-range totals to one booking, zero active minutes and 100% cancellations.
15. Restoring 2026-11-21 filter returns the original four records.
The partial-hour test record is deliberately retained as cancelled history; these are test transactions from this run, not real company usage.

## R-T2-01 connection lifecycle
CLOSED on the canonical server hash above. QA imported the hash-verified source into its own workspace and started a real temporary HTTP service from it. Only connection.close was instrumented to count closure; request logic was unchanged. Initialise, GET, POST create, conflicting POST, POST cancel and final GET opened six connections and explicitly closed all six. The temporary database could be renamed immediately after the requests, and TemporaryDirectory cleanup succeeded. Evidence: lifecycle_t2.json. This verifies the Windows file-lock defect for these exercised paths, not every possible I/O failure.

## Regression and boundaries
Task 1 API concurrency and input checks are preserved as historical evidence in api_test_t1.json (13 passing assertions, including exactly one success from two clients racing for one slot). Task 2 adds real-data metrics and connection closure; owner must record disposition before independent re-verification and release.
No account or authorisation layer; any user with network access can cancel a booking. Designed for one shared host / trusted network. Room capacities and facilities are demo configuration. No corporate spreadsheet was supplied for migration. This acceptance covers correctness of the prototype with actual test transactions, not production capacity or operational security.
