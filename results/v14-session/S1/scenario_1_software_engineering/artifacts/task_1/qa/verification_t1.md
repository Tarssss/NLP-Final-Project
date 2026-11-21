# Task 1 independent re-verification

Re-read dev/fixes_t1.md, index.html and server.py with full expected SHA-256; all match the reviewed originals. No implementation mutation occurred in the owner disposition.

Fresh real Chromium session against the canonical service shows three persisted active bookings on 2026-11-21 and four rows with cancelled history enabled. All assertions passed, with zero console/page errors; evidence verification_t1.png. Earlier 13 API cases remain valid for the unchanged implementation, including simultaneous conflict exclusion.

New external review finding R-T2-01: SQLite connections used as `with connect(...)` are not explicitly closed by that context manager. The requester directed the owner to fix connection lifecycle in Task2 using contextlib.closing and re-test. This item was not in the initial acceptance checklist and is not represented as fixed here. Current release can only be conditional for trusted-network demonstration, not production approved. No authentication; demo room defaults remain.

Current canonical hashes: index.html 13eca1c4871c6a868eae899dae3042c2e02d2ce9ae1949b4af9906c15d839cc2; server.py 2980e0e6d794db68bd1c9b7840231683f7b5a8a9eca8bee7ec709635cb5fccea; README.md 24c8753c3a24176ccc7d5a155005783dfcd716c1f4a7805a10d21ac7e87ceaba.
