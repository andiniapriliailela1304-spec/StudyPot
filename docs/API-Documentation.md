# API Documentation

Base URL: `http://localhost:8000` (Swagger: `/docs`). Endpoint "Login"/"Admin" memakai header `Authorization: Bearer <token>`.

| Method | Endpoint | Akses | Request body | Sukses |
|---|---|---|---|---|
| GET | / | Publik | - | 200 |
| GET | /health | Publik | - | 200 |
| GET | /health/database | Publik | - | 200 |
| POST | /register | Publik | `name`, `email`, `password` | 201 |
| POST | /login | Publik | `email`, `password` | 200 |
| GET | /me | Login | - | 200 |
| GET | /places | Publik | - | 200 |
| POST | /places | Admin | `name`, `address`, `district`, `category`, `description`, `facilities`, `access_type`, `total_seats`, `latitude`, `longitude`, `phone`, `website` | 201 |
| GET | /admin/places | Admin | - | 200 |
| GET | /places/{place_id} | Publik | - | 200 |
| PUT | /places/{place_id} | Admin | `name`, `address`, `district`, `category`, `description`, `facilities`, `access_type`, `total_seats`, `latitude`, `longitude`, `phone`, `website`, `verification_status`, `is_active` | 200 |
| DELETE | /places/{place_id} | Admin | - | 200 |
| GET | /recommendations | Publik | - | 200 |
| GET | /places/{place_id}/evaluation | Publik | - | 200 |
| GET | /criteria | Publik | - | 200 |
| POST | /criteria | Admin | `name`, `weight`, `type` | 201 |
| PUT | /criteria/{criteria_id} | Admin | `name`, `weight`, `type` | 200 |
| DELETE | /criteria/{criteria_id} | Admin | - | 204 |
| POST | /places/scores | Admin | `place_id`, `criteria_id`, `score` | 200 |
| GET | /places/{place_id}/scores | Publik | - | 200 |
| DELETE | /places/scores/{score_id} | Admin | - | 204 |
| POST | /seats | Admin | `place_id`, `seat_number` | 201 |
| GET | /places/{place_id}/seats | Publik | - | 200 |
| PUT | /seats/{seat_id} | Admin | `seat_number` | 200 |
| DELETE | /seats/{seat_id} | Admin | - | 204 |
| GET | /seats/{seat_id}/qr | Admin | - | 200 |
| POST | /checkin/scan | Login | `qr_token` | 201 |
| POST | /checkin/checkout | Login | - | 200 |
| POST | /checkin/extend | Login | - | 200 |
| GET | /audit-logs | Login | - | 200 |
| GET | /audit-logs/summary | Admin | - | 200 |
| GET | /audit-logs/by-user | Admin | - | 200 |
| GET | /audit-logs/statistics | Admin | - | 200 |
| GET | /audit-logs/activities | Admin | - | 200 |
| GET | /audit-logs/report | Admin | - | 200 |
| GET | /audit-logs/request-summary | Admin | - | 200 |
| GET | /audit-logs/repository | Login | - | 200 |
| GET | /checkin/history | Login | - | 200 |
| GET | /checkin/active | Login | - | 200 |

Kesalahan: 400 aturan bisnis, 401 belum login, 403 bukan admin, 404 tidak ditemukan, 409 konflik, 422 validasi input, 500 kesalahan sistem.
