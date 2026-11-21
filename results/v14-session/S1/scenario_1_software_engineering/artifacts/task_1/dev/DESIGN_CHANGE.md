# Design change

The early lead/scope.md A1 was a provisional single-browser assumption. During implementation the requester clarified that independent users must share availability. It is superseded by a Python standard-library service and SQLite transaction-bound booking. Dev/index.html and server.py are the unique implementation originals. README.md now describes this architecture. All clients use one server/database. The demo-room, local-time and unauthenticated prototype limits remain explicit; no production security claim is made.
