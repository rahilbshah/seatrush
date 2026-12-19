---
paths:
  - "backend/**"
---
<!-- last-reviewed: 2026-12-18 -->
# Component: backend (app)

**Purpose:** the main HTTP API for fans, organizers and admins.
**Stack:** Python 3.13, FastAPI, Pydantic v2, SQLAlchemy 2.x async + asyncpg, Alembic, uv.

## Structure (by type, ADR-0002; full tree in `docs/PROJECT_STRUCTURE.md`)
```
backend/seatrush/
  main.py            the FastAPI app: middleware, router registration
  core/              config, database, logging, errors, security, pagination
  routers/           <domain>.py: HTTP in/out only, no business logic, no SQL
  schemas/           <domain>.py: Pydantic request/response models
  services/          <domain>.py: business rules; owns transactions
  repositories/      <domain>.py: all SQL (including locking queries)
  models/            <entity>.py: SQLAlchemy models
backend/tests/       mirrors seatrush/: tests/services/, tests/routers/, ...
```
Domains: auth, venues, events, inventory, orders, payments, tickets, ...

## Rules
- One file per domain in each layer (`services/orders.py`, `repositories/orders.py`).
  No `utils.py` or `helper/` dumping grounds. (ADR-0002)
- Imports only go down: routers → services → repositories → models. `core/` imports
  nothing else from `seatrush/`. Enforced by import-linter in `make lint` and CI. (ADR-0002)
- A file past ~400 lines becomes a subfolder (`services/orders/`). (ADR-0002)
- Services own transactions. Repositories never commit. (setup)
- Request/response schemas are separate from DB models; never return a model directly. (setup)
- Use `async def` end to end; never call blocking I/O inside a request handler. CPU-heavy
  calls (argon2) run in a worker thread. (setup; confirmed task 10a)
- One `AsyncSession` per request via a dependency; never share sessions across tasks.
  (setup; confirmed task 03)
- Raise domain exceptions in services; one handler in `core/errors.py` maps them to the
  error shape. (setup; confirmed `core/errors.py`, commit ead40a1)
- Config: one settings class in `core/config.py`. (setup; confirmed task 03)

## Auth (ADR-0003)
- Sessions live in Redis; the browser only holds a random session ID in a cookie. (ADR-0003)
- Session IDs have at least 64 bits of entropy and are renewed after login. (ADR-0003)
- Session cookie: `HttpOnly`, `SameSite`, and `Secure` in production. (ADR-0003)
- Passwords are hashed and verified only through `core/security.py` (argon2, off the
  event loop); the plain password is never stored or logged. (ADR-0003, task 10a)

## Parameters
The real values live in `seatrush/core/config.py`. This table records *why*. `/checkup`
verifies the two match.

| Parameter | Value | Why / proven by |
|---|---|---|
| DB pool size | TBD | Set in Phase 2 from load-test data |
| Request timeout | TBD | |
| DB connect timeout | 5 s | asyncpg default is 60 s; a dead DB must fail fast (task 03, 2026-11-28) |
| DB query timeout | 2 s | asyncpg default is no limit; one stuck query must not hold a connection forever (task 03) |
| Redis connect timeout | 2 s | A dead Redis must fail fast, same reason as the DB (task 04) |
| Redis socket (command) timeout | 5 s | No Redis command may hang a request forever (task 04) |
| `/readyz` DB check timeout | 2 s | The load balancer polls every few seconds; a slow DB must answer 503 quickly (task 03) |
| Session lifetime | 24 h (`session_ttl_seconds`) | Fixed, no idle timeout yet; NIST AAL2's 24 h overall limit, quoted in the OWASP Session Management Cheat Sheet (task 10c) |
| Seat hold duration | 10 min | Product rule (`docs/PRODUCT.md`) |
| Max tickets per user per event | 4 | Product rule |

## Gotchas we've hit
- (none yet)
