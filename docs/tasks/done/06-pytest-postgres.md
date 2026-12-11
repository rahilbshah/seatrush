# 06 — pytest against a real Postgres, isolated per test   ★★

**Goal:** tests that touch the database run against a real Postgres 16, and every test
starts from empty tables, whatever order the tests run in.
**Why it matters:** Phase 1's oversell fix is tested with real locks and transactions.
SQLite or mocks can't show those bugs (our rule: `.claude/rules/topics/testing.md`).
Rollback-per-test is the same begin → work → rollback move you'll use in bookings.
**Roadmap:** "pytest setup with a real Postgres test database (not SQLite) and per-test
isolation".
**New dependencies:** `testcontainers[postgres]` 4.15.0 (dev only; added by Claude
2026-12-03 after Rahil chose it).

## Who writes what (worked example → your turn)
- **Claude (done):** in `backend/tests/conftest.py`
  - `pytest_configure`: starts `postgres:16.11` in Docker, points `DATABASE_URL` at it,
    runs `alembic upgrade head`; `pytest_unconfigure` stops it.
  - `db_connection`: the **worked example**, read its docstring line by line.
- **You:** the `db_session` fixture (step 2). It's the same shape as `db_connection`.
- **Claude (after you):** the tests that prove isolation, and a `client` fixture.

## Done when
- [ ] `make test` starts the test Postgres by itself (no `make up` needed) and passes.
- [ ] `db_session` gives each test an `AsyncSession` bound to `db_connection`.
- [ ] A `session.commit()` inside a test still gets rolled back after the test.
- [ ] Two tests that insert the **same email** both pass (proves nothing leaks between them).
- [ ] `make lint` passes.

## Your steps
1. Read `db_connection` in `tests/conftest.py`. Run `make test` and watch the first line:
   `Running upgrade -> 1d81dc403193`: that's your migration running in the test database.
2. Write `db_session` under the `TODO(Rahil)` line:
   - it **takes** `db_connection` as a parameter (fixtures can use other fixtures);
   - it creates an `AsyncSession` bound to that connection;
   - it `yield`s the session, then closes it.
3. Tell Claude (or just save; watch mode will see it). Claude adds the tests.

**Think first:** the code under test will call `session.commit()`. Normally that ends the
transaction for real. How can a commit inside the test *not* escape the outer transaction
that `db_connection` rolls back?
*(Tested 2026-12-11. Commit and rollback behave the same with the default
`join_transaction_mode` ("conditional_savepoint") and with "create_savepoint". The
difference is a **database error** inside a test, like a duplicate email: with the default,
the error ends the outer transaction, and the fixture's rollback no longer covers the test
(SQLAlchemy warns "transaction already deassociated from connection"). With
"create_savepoint" the outer transaction stays open. So set it.)*

## Check yourself
```
make test       # first line shows the migration; all tests pass
make lint
```

## Hints (open one at a time)
<details><summary>Level 1: nudge</summary>

Copy the shape of `db_connection`: make something, `yield` it, clean up after. What you
make this time is a session instead of a connection.
</details>
<details><summary>Level 2: concept + docs</summary>

- A session can *join* a transaction that's already open on a connection. With
  `join_transaction_mode="create_savepoint"`, even a database error inside the test only
  rolls back to a savepoint; the outer transaction (and the fixture's rollback) stays in charge.
  [SQLAlchemy: Joining a Session into an External Transaction](https://docs.sqlalchemy.org/en/21/orm/session_transaction.html#joining-a-session-into-an-external-transaction-such-as-for-test-suites)
- Async fixtures and tests run with anyio's plugin (already installed):
  [anyio testing](https://anyio.readthedocs.io/en/stable/testing.html)
</details>
<details><summary>Level 3: shape</summary>

```
@pytest.fixture
async def db_session(db_connection) -> AsyncIterator[AsyncSession]:
    session = AsyncSession(bound to db_connection, join as a savepoint, keep objects after commit)
    yield session
    close the session
```
</details>
<details><summary>Level 4: partial code with one gap</summary>

```python
@pytest.fixture
async def db_session(db_connection: AsyncConnection) -> AsyncIterator[AsyncSession]:
    session = AsyncSession(
        bind=db_connection,
        # TODO(Rahil): the setting that keeps the outer transaction alive after an error
        expire_on_commit=False,
    )
    yield session
    await session.close()
```
</details>

## Notes
<!-- notes:start -->
Updated 2026-12-11 (watch mode)
**Status:**
- ✅ `make test` starts its own Postgres (it also passed today while the dev Postgres was stopped)
- ✅ `db_session` (Rahil): bound to `db_connection`, `create_savepoint`, closed after the test
- ✅ commit inside a test is rolled back after the test
- ✅ same-email tests pass; no SQLAlchemy warnings even with `-W error::sqlalchemy.exc.SAWarning`
- ✅ `make lint` · `make test`: 15 passed

All done. Committed by Claude.
<!-- notes:end -->
