import os
from collections.abc import AsyncIterator

import pytest
from alembic.config import Config
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncSession, create_async_engine
from sqlalchemy.pool import NullPool
from testcontainers.community.postgres import PostgresContainer
from testcontainers.community.redis import RedisContainer

from alembic import command

# Same image as compose.yaml, so tests run against the Postgres we deploy.
POSTGRES_IMAGE = "postgres:16.11"
REDIS_IMAGE = "redis:7.4.11"

_postgres: PostgresContainer | None = None
_redis: RedisContainer | None = None


def pytest_configure(config: pytest.Config) -> None:
    """Start a throwaway Postgres (migrated) and Redis, before any test module imports the app.

    The app reads DATABASE_URL once, at import time (core/database.py), so it must point at
    the test container before collection. Assigned, not setdefault: a DATABASE_URL left in
    your shell must never send tests to a real database.
    """
    global _postgres, _redis
    _postgres = PostgresContainer(POSTGRES_IMAGE, driver="asyncpg")
    _postgres.start()
    os.environ["DATABASE_URL"] = _postgres.get_connection_url()

    # Sessions live in Redis (ADR-0003), so auth tests need a real one, like Postgres.
    _redis = RedisContainer(REDIS_IMAGE)
    _redis.start()
    host, port = _redis.get_container_host_ip(), _redis.get_exposed_port(6379)
    os.environ["REDIS_URL"] = f"redis://{host}:{port}/0"

    command.upgrade(Config("alembic.ini"), "head")


def pytest_unconfigure(config: pytest.Config) -> None:
    if _postgres is not None:
        _postgres.stop()
    if _redis is not None:
        _redis.stop()


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture
async def db_connection() -> AsyncIterator[AsyncConnection]:
    """WORKED EXAMPLE: one database connection with an open transaction per test.

    1. A fresh engine per test with NullPool: every test runs in its own event loop, and a
       pooled asyncpg connection can't move between loops. NullPool means "no pool".
    2. connect() opens one real connection to Postgres.
    3. begin() starts a transaction. Everything the test writes happens inside it.
    4. yield hands the connection to the test (or to the next fixture).
    5. After the test, rollback() throws away everything it wrote. The next test starts
       from the same empty tables, whatever order the tests run in.
    """
    engine = create_async_engine(os.environ["DATABASE_URL"], poolclass=NullPool)
    async with engine.connect() as connection:
        transaction = await connection.begin()
        yield connection
        await transaction.rollback()
    await engine.dispose()


# Written by Rahil (task 06): a session joined to the test transaction as a savepoint, so even
# a database error inside a test leaves the outer transaction (and its rollback) in charge.
@pytest.fixture
async def db_session(db_connection: AsyncConnection) -> AsyncIterator[AsyncSession]:
    session = AsyncSession(
        bind=db_connection, expire_on_commit=False, join_transaction_mode="create_savepoint"
    )
    yield session
    await session.close()


@pytest.fixture
async def redis_client() -> AsyncIterator[Redis]:
    """A Redis client for this test's event loop; the database is emptied afterwards.

    A new client per test, not the app's cached one: an asyncio connection can't move between
    event loops, and every test gets its own loop.
    """
    client = Redis.from_url(
        os.environ["REDIS_URL"], decode_responses=True, socket_timeout=5, socket_connect_timeout=2
    )
    yield client
    await client.flushdb()
    await client.aclose()
