# StudySpot API Contract

The FastAPI application currently exposes the routes below without an `/api`
prefix. Swagger and the machine-readable contract are available at `/docs` and
`/openapi.json`.

## Authentication

| Method | Path | Access |
| --- | --- | --- |
| POST | `/register` | Public; creates a student account |
| POST | `/login` | Public |
| GET | `/me` | Authenticated |

Admin accounts are provisioned locally with `python create_admin.py`; public
registration cannot assign the admin role.

## Places, criteria, and recommendations

| Method | Path | Access |
| --- | --- | --- |
| GET | `/places` | Public |
| GET | `/places/{place_id}` | Public |
| GET | `/admin/places` | Admin; includes inactive places |
| POST | `/places` | Admin |
| PUT | `/places/{place_id}` | Admin |
| DELETE | `/places/{place_id}` | Admin; soft-deactivates |
| GET | `/recommendations` | Public; SAW |
| GET | `/places/{place_id}/evaluation` | Public; deterministic mock evaluator |
| GET | `/criteria` | Public |
| POST | `/criteria` | Admin |
| PUT | `/criteria/{criteria_id}` | Admin |
| DELETE | `/criteria/{criteria_id}` | Admin; blocked when scores reference it |
| POST | `/places/scores` | Admin; creates or updates one score |
| GET | `/places/{place_id}/scores` | Public |
| DELETE | `/places/scores/{score_id}` | Admin |

SAW returns only active, verified places. The total criterion weight must be
1.0; every active, verified place must have a positive score for each criterion.
Criteria and weights can be configured by administrators as long as their
weights total 1.0 and each type is `benefit` or `cost`. Benefit values use
`value / maximum`; cost values use `minimum / value`.

## Seats and check-in

| Method | Path | Access |
| --- | --- | --- |
| POST | `/seats` | Admin |
| GET | `/places/{place_id}/seats` | Public |
| PUT | `/seats/{seat_id}` | Admin; changes an available seat's number |
| DELETE | `/seats/{seat_id}` | Admin; only if unused and without history |
| GET | `/seats/{seat_id}/qr` | Admin |
| POST | `/checkin/scan` | Student |
| POST | `/checkin/extend` | Authenticated user with an active session |
| POST | `/checkin/checkout` | Authenticated user with an active session |
| GET | `/checkin/active` | Authenticated |
| GET | `/checkin/history` | Authenticated; own records |

An active session lasts three hours and can be extended twice by three hours.
Expiry is processed by the FastAPI worker every 60 seconds. Check-in, seat
status, and audit-log writes share a database transaction.

## Audit and health

| Method | Path | Access |
| --- | --- | --- |
| GET | `/audit-logs` | Admin sees all; students see their own |
| GET | `/audit-logs/summary` | Admin |
| GET | `/audit-logs/by-user` | Admin |
| GET | `/audit-logs/statistics` | Admin |
| GET | `/audit-logs/activities` | Admin |
| GET | `/audit-logs/report?view=summary` | Admin; activity counts and users |
| GET | `/audit-logs/report?view=timeline` | Admin; activity timeline |
| GET | `/audit-logs/repository` | Admin sees all; students see their own |
| GET | `/audit-logs/request-summary` | Admin |
| GET | `/health` | Public |
| GET | `/health/database` | Public |

Every HTTP request is recorded in the existing `audit_logs` table with the
`HTTP_REQUEST` activity type. Its description stores the IP address, endpoint,
and response status as JSON; no schema migration is required. The request
summary reports the all-time request count, frequency and endpoints grouped by
status, unique IP addresses, and request history.

## Socket.IO

Default endpoint: `http://localhost:3001`. A client can emit `join_place` with
a positive `place_id` and `leave_place` to stop receiving that place's room
updates. Events include:

- `online_users`: current connected Socket.IO clients and timestamp. This is
  connection count, not a count of distinct authenticated people.
- `seat_update`, `occupancy_update`, and `live_update`: pushed every five
  seconds with a timestamp.
- `activity_update`: a change in a seat's StudySpot status.

Seat status only represents StudySpot check-ins, not physical occupancy.
