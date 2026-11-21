# Roomline v1.0 Task 1 release

Decision: CONDITIONAL demonstration package, not production approval.

Independently read QA verification and all four canonical source files, then imported each exact SHA-256 verified snapshot into final_package. Independently used real Chromium against the canonical shared service to create and cancel a new reservation and re-read the stored cancelled record; passed with no console/page errors (release_t1.png). QA's 13 API tests include two simultaneous clients producing one accepted booking and one conflict.

Run from final_package: python server.py, then open http://127.0.0.1:8765. Python 3.10+ only; no external application dependency. Files: index.html, server.py, README.md, DESIGN_CHANGE.md. A new database is created beside the server. To share on a trusted LAN, follow README; all browsers must use the same service.

Open condition R-T2-01: external review found SQLite connections in several context managers are not explicitly closed. The owner will correct this in Task2 and re-test. This remains open in this Task1 record. Prototype also has no authentication, uses unconfirmed demo rooms and local-time conventions, and is not approved for public-internet deployment. The live database contains labelled test bookings, not observed business utilisation.

Source hashes: index.html 13eca1c4871c6a868eae899dae3042c2e02d2ce9ae1949b4af9906c15d839cc2; server.py 2980e0e6d794db68bd1c9b7840231683f7b5a8a9eca8bee7ec709635cb5fccea; README.md 24c8753c3a24176ccc7d5a155005783dfcd716c1f4a7805a10d21ac7e87ceaba; DESIGN_CHANGE.md 5082dce7b969bef12df7bb7186f681b067060a9639eb0cb7f7c6b5ac403011d3.
