# 03 — Async SQLAlchemy engine + session; `/readyz` checks Postgres   ★★

**Goal:** the backend connects to Postgres through one async engine, and `GET /readyz`
answers 200 only when Postgres answers, 503 when it doesn't.
**Why it matters:** `/healthz` says "the process is alive"; `/readyz` says "I can serve
traffic". A load balancer (ALB on AWS) must stop sending requests to a task whose database
is gone, without killing the task. Mixing the two is a classic way to turn a DB blip into
a restart storm.
**Roadmap:** Phase 0 backend scaffold: "`/readyz` (checks Postgres and Redis)". Redis
comes in task 04.
**New dependencies:** `sqlalchemy[asyncio]` (2.1.6, the extra adds `greenlet`) and `asyncpg` (0.32.0), latest on PyPI
2026-10-25. Both are in the stack (`CLAUDE.md`). Say yes in chat before `uv add`.

## Done when
- [ ] `database_url` is a setting in `core/config.py` (no default with a real password).
- [ ] `core/database.py` creates **one** async engine and a session factory, and exposes a
      FastAPI dependency that yields one `AsyncSession` per request.
- [ ] The engine has explicit timeouts: connecting and running a query can't hang forever.
- [ ] `GET /readyz` runs `SELECT 1`; 200 `{"status":"ready"}` when it works, 503 when it
      doesn't. The 503 body never contains the DB error text or the URL.
- [ ] The engine is disposed when the app shuts down.
- [ ] Tests: `/readyz` → 200 with a working DB, 503 when the DB call fails. The 503 test
      needs no running Postgres.
- [ ] ruff, mypy (strict) and pytest pass.

## Your steps
1. Done by Claude 2026-10-25: `uv add "sqlalchemy[asyncio]" asyncpg`.
2. Add `database_url` to `Settings`.
3. `core/database.py`: engine, session factory, `get_session` dependency.
4. `routers/health.py`: add `/readyz` next to `/healthz`.
5. `main.py`: dispose the engine on shutdown.
6. Tests in `tests/routers/test_health.py`.
7. In Compose: `docker compose stop postgres`, call `/readyz`, start it again.

Think before you write: `/readyz` is called every few seconds by the load balancer.
What happens if Postgres is slow and each call waits 60 seconds?

## Check yourself
```
cd backend && uv run ruff check . && uv run ruff format --check . && uv run mypy . && uv run pytest
docker compose up -d --build
curl -s -w ' %{http_code}\n' localhost:8000/readyz          # {"status":"ready"} 200
docker compose stop postgres
curl -s -w ' %{http_code}\n' localhost:8000/readyz          # 503, fast, no error text
docker compose start postgres
```

## Hints (open one at a time)
<details><summary>Level 1: nudge</summary>

Where does the engine live: created on every request, or once for the whole app? And
which layer is allowed to know about it (`core/` imports nothing else from `seatrush/`)?
</details>
<details><summary>Level 2: concept + docs</summary>

- Async engine and `async_sessionmaker`:
  [SQLAlchemy 2.1 asyncio](https://docs.sqlalchemy.org/en/21/orm/extensions/asyncio.html)
- Pool settings (`pool_pre_ping`, `pool_size`, `pool_timeout`):
  [SQLAlchemy pooling](https://docs.sqlalchemy.org/en/21/core/pooling.html)
- asyncpg `connect()` has `timeout` (connecting, default **60 s**) and `command_timeout`
  (queries, default **None = no timeout**). Pass them through `connect_args`.
  [asyncpg API](https://magicstack.github.io/asyncpg/current/api/index.html)
- One session per request with `yield`:
  [FastAPI dependencies with yield](https://fastapi.tiangolo.com/tutorial/dependencies/dependencies-with-yield/)
- Shutdown work: [FastAPI lifespan events](https://fastapi.tiangolo.com/advanced/events/)
- Tests that need no DB: override the dependency with `app.dependency_overrides`.
</details>
<details><summary>Level 3: shape</summary>

```
core/database.py
  engine = create async engine(settings.database_url,
                               pre-ping on, connect timeout, command timeout)
  session factory = async_sessionmaker(engine, expire_on_commit=False)
  async def get_session(): async with factory() as session: yield session

routers/health.py
  /readyz(session = Depends(get_session)):
      try: await session.execute(text("SELECT 1"))
      except SQLAlchemyError / OSError / TimeoutError: return 503 {"status": "not_ready"}
      return {"status": "ready"}

main.py
  lifespan: yield, then await engine.dispose()
```
</details>
<details><summary>Level 4: partial code with one gap</summary>

```python
engine = create_async_engine(
    settings.database_url,
    pool_pre_ping=True,
    connect_args={"timeout": 2, "command_timeout": 2},
)
SessionFactory = async_sessionmaker(engine, expire_on_commit=False)


async def get_session() -> AsyncIterator[AsyncSession]:
    # TODO(Rahil): open a session from the factory and yield it
    ...
```
</details>

## Notes
<!-- notes:start -->
Updated 2026-11-28 (watch mode)
**Status:**
- ✅ `database_url` setting
- ✅ One engine + `async_sessionmaker` + `get_db` per request
- ✅ Timeouts: connect 5 s, query 2 s; `/readyz` 2 s
- ✅ `/readyz`: 200 ready / 503 unready, no error text
- ✅ Engine disposed on shutdown; app starts even when the DB is down
- ✅ Tests: 9 pass
- ✅ ruff, format, mypy (strict): clean

All done. Next: commit, move this file to `done/`.
<!-- notes:end -->
