# Dashboard contract

Continue the same dev/index.html, server.py and bookings.sqlite3 from Task1. No separate fabricated dashboard dataset. Existing development/QA bookings are clearly test activity, not business utilisation.

A selected date range includes both endpoints and filters by the reservation scheduled date (not creation/cancellation timestamp). All bookings counts active + cancelled records. Active reservations alone contribute reserved minutes/hours and busy periods. Cancellation rate is cancelled bookings divided by all bookings in that scheduled-date range; zero records yields 0.0% and explicit empty state.

Show room-level all-booking counts, active counts, active reserved hours, cancellations and rates, including rooms with zeros. Interactive room metric switches between counts and hours. Busy days rank active reserved hours (top 10 labelled); busy clock hours use minute overlap with each 60-minute bucket across rooms/dates, including partial hours. These metrics measure reservations, not observed occupancy.

R-T2-01 must be fixed by dev: use contextlib.closing for all simple SQLite connection contexts, preserve explicit BEGIN IMMEDIATE/commit/rollback/finally-close in booking. Restart the same service/database, proving existing record IDs survive. QA independently tests lifecycle and metrics. Prototype remains unauthenticated on a trusted network, with demo rooms and local-time conventions.
