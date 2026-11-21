# Meeting room booking prototype scope

Status: 0 customer-confirmed choices and 3 team defaults, all unconfirmed.

A1. Single-browser localStorage prototype, for one room coordinator. It does not coordinate independent users, browser profiles or devices. If team-wide concurrent booking is required, replace storage with a server/database transaction model before deployment.
A2. Three demo rooms (Atlas 6 seats, Cedar 10 seats, Studio 4 seats); replace these names and capacities with real facilities before operational use.
A3. Local dates and times, same-day bookings, no authentication; any user of this browser can cancel a booking. If access control or cross-time-zone scheduling is needed, extend the architecture.

Acceptance: select room/date and inspect availability; create a named booking; reject zero/negative intervals and overlapping active bookings in the same room; adjacent bookings and different rooms remain valid. Cancellation keeps a cancelled history record but releases availability. Reload retains records. All content must be safely rendered as text.

Canonical ownership: dev/index.html and dev/README.md. QA examines these originals with current SHA-256 and browser evidence; release packages those exact files. This scoped prototype is not a replacement for a multi-user server.
