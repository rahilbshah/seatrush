# 05 — Alembic + first migration (`users` table)   ★★

**Goal:** the database schema is created by Alembic migrations, never by hand, and the
first migration creates a `users` table.
**Why it matters:** every later phase changes the schema (seats, orders, holds). On AWS
the migration runs once per deploy, before the new code takes traffic. A migration that
can't be undone, or that locks a big table, is a classic way to cause an outage.
**Roadmap:** "Async SQLAlchemy session handling + Alembic; first migration (`users` table)"
and `make migrate` from the Makefile line.
**New dependencies:** `alembic` (1.20.1, latest on PyPI 2026-11-30). Say yes in chat
before Claude runs `uv add alembic`.

## Done when
- [ ] `backend/alembic/` exists, created with Alembic's **async** template, and `env.py`
      reads the database URL from your settings (no URL written in `alembic.ini`).
- [ ] A declarative `Base` in `seatrush/models/base.py` and a `User` model in
      `seatrush/models/user.py`.
- [ ] `users` table follows our data rules (`.claude/rules/global.md`):
      - a **UUID** primary key made by Postgres (one id per row; global.md, 2026-11-30)
      - `email` (unique), `password` (stores only the hash)
      - `created_at` and `updated_at`, timezone-aware
- [ ] One migration file creates the table; its `downgrade()` drops it.
- [ ] `make migrate` applies all migrations.
- [ ] Proof: `upgrade head` → `downgrade -1` → `upgrade head` all work, and `\d users`
      in psql shows the table.
- [ ] `make lint` and `make test` pass. (Claude writes any tests.)

## Your steps
1. Claude runs `uv add alembic` (after your yes).
2. `cd backend && uv run alembic init -t async alembic`.
3. `models/base.py` and `models/user.py`.
4. `alembic/env.py`: use your settings for the URL, and your `Base.metadata` as the target.
5. `uv run alembic revision --autogenerate -m "create users table"`, then **read the
   generated file line by line** (our rule: autogenerate misses things).
6. Add `migrate` to the Makefile.

**Think first:** where should migrations run: on your Mac or inside the backend
container? Your `.env` says the host is `postgres`. Who can resolve that name? And on
AWS later, which of the two looks like a deploy step?

## Check yourself
```
make migrate
docker compose exec postgres psql -U seatrush -d seatrush -c '\d users'
cd backend && uv run alembic downgrade -1 && uv run alembic upgrade head   # or inside the container
make lint && make test
```

## Hints (open one at a time)
<details><summary>Level 1: nudge</summary>

Alembic only needs two things from your app: how to connect, and what the tables should
look like. Where do those two things already live in SeatRush?
</details>
<details><summary>Level 2: concept + docs</summary>

- Templates: `alembic list_templates` shows `async - Generic single-database
  configuration with an async dbapi`. [Alembic tutorial](https://alembic.sqlalchemy.org/en/latest/tutorial.html)
- Autogenerate compares `target_metadata` with the database; it can't see everything.
  [What autogenerate detects](https://alembic.sqlalchemy.org/en/latest/autogenerate.html)
- Typed models with `Mapped[...]` and `mapped_column(...)`:
  [SQLAlchemy 2.1 declarative tables](https://docs.sqlalchemy.org/en/21/orm/declarative_tables.html)
- Postgres 16 can create UUIDs itself with `gen_random_uuid()`.
  [Postgres UUID functions](https://www.postgresql.org/docs/16/functions-uuid.html)
- Timestamps: `DateTime(timezone=True)` maps to `timestamptz`; `server_default=func.now()`.
</details>
<details><summary>Level 3: shape</summary>

```
models/base.py
  class Base(DeclarativeBase): pass

models/user.py
  class User(Base):
      __tablename__ = "users"
      id:            uuid primary key, default made by Postgres
      email:         text, unique, not null
      password: text, not null (hash only)
      created_at:    timestamptz, default now()
      updated_at:    timestamptz, default now(), changes on update

alembic/env.py
  config URL  <- your settings' database_url
  target_metadata = Base.metadata  (and import models so User is registered)
```
</details>
<details><summary>Level 4: partial code with one gap</summary>

```python
class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True, server_default=text("gen_random_uuid()")
    )
    email: Mapped[str] = mapped_column(unique=True)
    password: Mapped[str]  # hash only
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    # TODO(Rahil): updated_at, which also changes when the row is updated
```
</details>

## Notes
<!-- notes:start -->
Updated 17:25 (watch mode)
**Status:**
- ✅ `backend/alembic/`: async template, URL from settings, sees the `users` table
- ✅ `Base` + `models/user.py`
- ✅ `users` table follows the data rules
- ✅ Migration `1d81dc403193` with a working `downgrade()`
- ✅ `make migrate` (in `help` and `.PHONY`)
- ✅ Proof: downgrade → `users` gone → `make migrate` → back at `1d81dc403193`, 6 columns
- ✅ `make lint` · ✅ `make test` (11)

All done. Committed by Claude.
<!-- notes:end -->
