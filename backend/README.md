# StudySpot Backend

## Requirements

- Windows PowerShell
- Python 3.13
- PostgreSQL
- Node.js 18 or newer for the Socket.IO server

Do not commit `.env`. On a fresh checkout, copy the example and replace the
placeholder values:

```powershell
Copy-Item ..\.env.example ..\.env
```

Generate a signing secret with:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

Set `DATABASE_URL` to the PostgreSQL connection string, `SECRET_TOKEN` to a
random value of at least 32 characters, and `CORS_ORIGINS` to the exact
frontend origins. The example uses local development origins only.

## Install and initialize

From `D:\StudySpot\backend`:

```powershell
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m alembic upgrade head
python seed.py
python create_admin.py
uvicorn main:app --reload
```

`alembic upgrade head` is for a new/empty database. For an existing database
created by `create_tables.py`, first inspect its schema and back it up; do not
run the initial migration against already-created tables. Only mark an
existing schema as migrated with `python -m alembic stamp head` after verifying
that it matches the migration. `create_tables.py` remains available for
development but does not update existing schemas.

The sample place seeder intentionally does not insert locations: no verified
place, facility, price, or seat dataset was supplied. Add real place data via
the admin API and create seat rows there so availability represents recorded
StudySpot check-ins only.

## API and tests

- Swagger UI: `http://127.0.0.1:8000/docs`
- OpenAPI JSON: `http://127.0.0.1:8000/openapi.json`
- Health: `http://127.0.0.1:8000/health`

Run isolated service tests (they use in-memory SQLite and do not contact the
configured PostgreSQL database):

```powershell
python -m pytest -q tests
```

The older root-level `test_*.py` helper scripts are guarded so test discovery
does not connect to or write to the configured database.

## Socket.IO real-time service

In another PowerShell window:

```powershell
Set-Location D:\StudySpot\websocket-server
npm install
npm test
npm start
```

The server polls the public place/seat API every five seconds. Its test starts
two Socket.IO clients and verifies snapshot delivery and the online connection
count. It is not a count of unique logged-in users.

## CSR/SSR and Lighthouse readiness

The WebSocket Node.js server also serves the Materi 10 rendering examples at
`http://localhost:3001/csr` and `http://localhost:3001/ssr`. Start PostgreSQL
and FastAPI as described above, then start the Node.js server from
`D:\StudySpot-perbaikan\StudySpot\websocket-server`:

```powershell
npm start
```

Both pages retrieve the same public `GET /places` data from FastAPI. The server
proxies it through its same-origin `/api/places` endpoint:

- **CSR (`/csr`)** sends an initial HTML shell with a loading status. Browser
  JavaScript fetches `/api/places`, builds the list, and displays an empty or
  error state when needed.
- **SSR (`/ssr`)** fetches `/places` before responding and includes the place
  names and addresses in its initial HTML. Backend failures return HTTP 502
  with an error page.

The public place API returns active places from the configured database. The
pages do not add sample records or require changes to the database schema.
Run the WebSocket server tests, including CSR/SSR endpoint coverage, with:

```powershell
npm test
```

To measure Lighthouse, open each URL in Chrome, select the mobile device
profile and **Fast 3G** network throttling in DevTools, and run a Lighthouse
mobile audit. Record the date/build, exact URL, FCP, LCP, and Performance score
from the generated report. No Lighthouse results have been measured for these
pages yet.

| Date/build | URL | Network | FCP | LCP | Performance score |
| --- | --- | --- | --- | --- | --- |
| Not measured | `/csr` and `/ssr` | Fast 3G | — | — | — |

Keep JWTs out of public SSR output; pass them only to authenticated API
requests.

## Implemented and remaining work

Implemented in this backend: student registration/login, JWT authentication,
admin provisioning and authorization, CRUD for places/seats/criteria/scores,
unique QR tokens, check-in/checkout/extension/expiry, transactional audit
records, persisted HTTP request audit logs with in-memory status tracking,
SAW recommendations, a deterministic Pydantic `MockAIEvaluator`,
three exponential-backoff retries with fallback, JSON application logs, CORS
configuration, Alembic initial schema, and Socket.IO seat monitoring.

Not verified or not included: a live PostgreSQL integration run, automated
migration of an already-existing database, production deployment settings
(TLS, secret rotation, rate limiting, and multi-worker expiry coordination),
and measured Lighthouse performance. Lighthouse values must be reported from
an actual Lighthouse report, not inferred from API tests.
