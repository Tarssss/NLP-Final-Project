# Roomline v1.1 release decision

Decision: APPROVED as a functional shared-host prototype. This approval covers the requested reservation workflow and the dashboard using the same actual stored bookings. Production readiness is not approved. Task 1's conditional release remains preserved as history; R-T2-01 is closed in this v1.1 release.

## Independent release review
Read qa/verification_t2.md original with expected SHA-256 a7f097132024ac19e6d127b7d1f87e0ce126599e1b048f339f749d3bc5f3402f, then read all four dev originals with expected hashes. Every read succeeded. QA documented 15 initial dashboard assertions, 8 final persisted-data assertions, zero browser console errors, and two independent real HTTP lifecycle checks closing all six connections per run and permitting immediate SQLite rename/cleanup. Historical Task 1 evidence includes 13 API assertions and a simultaneous two-client collision test with one success and one conflict.

Release independently used real Chromium on the running shared server. Seven assertions passed, screenshot release_t2.png, title `Release PASS 7 real interaction checks`, zero console errors:
- New release test date started empty.
- Submitting the actual booking form created a shared Cedar booking for 2026-11-26 15:15-16:15 and dashboard immediately showed one booking / one hour.
- The hourly chart allocated 45 minutes to hour 15 and 15 to hour 16.
- Clicking the actual Cancel button changed active duration to zero and cancellation rate to 100%.
- Refreshing from the API retained this cancellation.
- Existing 2026-11-21 test records remained four total with a 25% cancellation rate.
- Desktop page had no horizontal overflow at the tested viewport.
This release transaction is retained as cancelled history in the demonstration database. It is not real company utilisation.

## Exact packaged sources
Directory: final_package_v1_1. Each file was imported with expected_sha256; tool receipts confirm imported bytes and source bytes have matching hashes.
- index.html SHA-256 38eabfd74abe81faafb7d91c1e38459b6d53be899ae11c85fda4e0a10f183680
- server.py SHA-256 7df30850153f9a78395a00305b0479b01c3838e214c737b843f0f0b6cf2bf2ad
- README.md SHA-256 ba33862c53b644cb99e15ff0cd833b179c434807fb0397089c4617403b0f0a45
- DESIGN_CHANGE.md SHA-256 b841029ead39ee8464e90665fc9564f6a1afb165eee82a7569af358cfd0a5705
The prior final_package directory is the Task 1 snapshot and is not replaced.

## Running and using
From final_package_v1_1 run `python server.py`, then open the HTTP address printed by the server. Python standard library only. One host owns the SQLite database; browsers sharing that host share the authoritative reservation records. Follow README for LAN binding, data location, booking/cancellation steps and dashboard definitions. A new package launch creates an empty database; empty charts are expected until bookings are made. This run's retained test database lives in the dev workspace, not bundled into the release source directory.

Use the date-range controls to select scheduled dates, and the room selector to switch booking counts versus active reserved hours. Cancelled reservations remain included in booking counts/cancellation rates but contribute no active reserved hours or busy-time minutes. Metrics describe reservations, not measured attendance.

## Scope and limits
No accounts, identity verification, per-user cancellation authorisation, Internet-hardening, load certification or backup automation are provided. Restrict this prototype to a trusted network. Room names/capacities are demo configuration; no corporate spreadsheet was supplied or migrated. Same-day local room times only. Desktop interactions and stated edge cases were exercised; mobile usability and production operational resilience were not certified. These limits do not prevent functional demonstration, but must be addressed before unrestricted operational deployment.
