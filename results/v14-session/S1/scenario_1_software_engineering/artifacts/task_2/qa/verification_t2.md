# Task 2 independent QA re-verification

Decision: PASS for functional prototype release. No open must-fix defects in the tested scope. R-T2-01 CLOSED.

I read the owner's original fixes_t2.md with expected SHA-256 b7fd970a1a3b1ee8903ff50f81493827fa35d3e707f94d202ddd319432752719. I separately reread the four current source files with their expected hashes; every check succeeded. The owner's zero-change disposition is consistent with actual bytes.

Verified canonical versions:
- dev/index.html 38eabfd74abe81faafb7d91c1e38459b6d53be899ae11c85fda4e0a10f183680
- dev/server.py 7df30850153f9a78395a00305b0479b01c3838e214c737b843f0f0b6cf2bf2ad
- dev/README.md ba33862c53b644cb99e15ff0cd833b179c434807fb0397089c4617403b0f0a45
- dev/DESIGN_CHANGE.md b841029ead39ee8464e90665fc9564f6a1afb165eee82a7569af358cfd0a5705

Fresh Chromium session: eight assertions passed, title `Final QA PASS 8 persisted-data checks`, zero console errors. Evidence verification_t2.png. On the live API, date 2026-11-21 still has four records, three active and one cancelled, 180 active minutes, 25% cancellations; all three rooms remain visible including unused Studio; there are 24 hour buckets with the expected 120/60 minute values at hours 09/10. The previously created partial-hour booking on 2026-11-24 remains cancelled history, contributes no active minutes and yields 100% cancellation for that date. Empty filters remain finite zeros. Switching to hours rerenders Atlas as 2.0 h. This reused persisted transactions from acceptance, not a separately fabricated chart dataset.

R-T2-01 was independently retested after owner disposition. Python verified the imported server bytes still match the current canonical hash, then reran actual HTTP initialise/read/create/conflict/cancel/read operations against a temporary SQLite database. All six connections explicitly closed, immediate database rename succeeded, and temporary-directory cleanup completed. Evidence verification_lifecycle_t2.json. The test instruments close only, preserving the implementation's request logic.

The previous acceptance_t2.md records the broader 15 checks, including actual creation and cancellation, invalid date-range handling and a 45-minute booking split across adjacent hour buckets. Historical api_test_t1.json records 13 API assertions including two-client simultaneous conflict prevention. No source change occurred after these checks. This final review does not claim load testing, authentication, authorisation, Internet deployment safety, comprehensive failure injection, or migration of an unavailable company spreadsheet. Existing rows are this run's test transactions. Release should independently check the interface and package these exact four files as v1.1 without overwriting Task 1 history.
