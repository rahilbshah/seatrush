---
paths:
  - "backend/**"
---
<!-- last-reviewed: 2026-10-22 -->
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
  nothing else from `seatrush/`. Enforced by import-linter in CI. (ADR-0002)
- A file past ~400 lines becomes a subfolder (`services/orders/`). (ADR-0002)
- Services own transactions. Repositories never commit. (setup)
- Request/response schemas are separate from DB models; never return a model directly.
- Use `async def` end to end; never call blocking I/O inside a request handler.
- One `AsyncSession` per request via a dependency; never share sessions across tasks.
- Raise domain exceptions in services; one handler in `core/errors.py` maps them to the
  error shape.
- Config: one settings class in `core/config.py`.

## Parameters
The real values live in `seatrush/core/config.py`. This table records *why*. `/checkup`
verifies the two match.

| Parameter | Value | Why / proven by |
|---|---|---|
| DB pool size | TBD | Set in Phase 2 from load-test data |
| Request timeout | TBD | |
| Seat hold duration | 10 min | Product rule (`docs/PRODUCT.md`) |
| Max tickets per user per event | 4 | Product rule |

## Gotchas we've hit
- (none yet)
