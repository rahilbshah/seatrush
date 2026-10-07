---
paths:
  - "apps/api/**"
---
<!-- last-reviewed: 2026-10-07 -->
# Component: api (app)

**Purpose:** the main HTTP API for fans, organizers and admins.
**Stack:** Python 3.12+, FastAPI, Pydantic v2, SQLAlchemy 2.x async + asyncpg, Alembic, uv.

## Structure (domain-first, ADR-0002; full tree in `docs/PROJECT_STRUCTURE.md`)
```
apps/api/app/
  main.py            app factory, middleware, router registration
  core/              config, database, logging, errors, security, pagination; imports no domain
  <domain>/          auth, venues, events, inventory, orders, payments, tickets, ...
    router.py        HTTP in/out only: no business logic, no SQL
    schemas.py       Pydantic request/response models
    models.py        SQLAlchemy models
    service.py       business rules; owns transactions
    repository.py    all SQL for this domain (including locking queries)
    dependencies.py · exceptions.py · constants.py   (only if needed)
apps/api/tests/<domain>/
```

## Rules
- Inside a domain: router → service → repository, never upward. Enforced by
  import-linter in CI. (ADR-0002)
- Cross-domain: call the other domain's `service` only, imported with an explicit name.
  Never import another domain's `repository` or `models`. (ADR-0002)
- Services own transactions. Repositories never commit. (setup)
- Request/response schemas are separate from DB models; never return a model directly.
- Use `async def` end to end; never call blocking I/O inside a request handler.
- One `AsyncSession` per request via a dependency; never share sessions across tasks.
- Raise domain exceptions in services; one handler in `core/errors.py` maps them to the
  error shape.
- Config: one global settings class in `core/config.py`; a domain may add its own
  settings class in `<domain>/config.py` when it has many settings.

## Parameters
The real values live in `app/settings.py`. This table records *why*. `/checkup`
verifies the two match.

| Parameter | Value | Why / proven by |
|---|---|---|
| DB pool size | TBD | Set in Phase 2 from load-test data |
| Request timeout | TBD | |
| Seat hold duration | 10 min | Product rule (`docs/PRODUCT.md`) |
| Max tickets per user per event | 4 | Product rule |

## Gotchas we've hit
- (none yet)
