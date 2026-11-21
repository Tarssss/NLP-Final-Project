# Design change

The early lead/scope.md A1 was a provisional single-browser assumption. During implementation the requester clarified that independent users must share availability. It is superseded by a Python standard-library service and SQLite transaction-bound booking. Dev/index.html and server.py are the unique implementation originals. README.md now describes this architecture. All clients use one server/database. The demo-room, local-time and unauthenticated prototype limits remain explicit; no production security claim is made.

Task2 v1.1: added a same-record dashboard with inclusive scheduled-date filters and explicitly defined active/cancelled metrics. Fixed R-T2-01 by closing all nontransactional SQLite connection contexts; booking transactions retain explicit rollback/commit/finally-close. Existing database and record IDs are retained.
