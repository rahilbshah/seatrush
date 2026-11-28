import asyncio
from collections.abc import AsyncIterator, Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient
from redis.exceptions import ConnectionError as RedisConnectionError
from sqlalchemy.exc import OperationalError

from seatrush.core.database import get_db
from seatrush.core.redis import get_redis
from seatrush.main import app
from seatrush.routers import health


class FakeSession:
    """Stands in for AsyncSession: /readyz only calls execute()."""

    def __init__(self, error: Exception | None = None, delay_s: float = 0.0) -> None:
        self.error = error
        self.delay_s = delay_s

    async def execute(self, statement: Any) -> None:
        await asyncio.sleep(self.delay_s)
        if self.error is not None:
            raise self.error


class FakeRedis:
    """Stands in for redis.asyncio.Redis: /readyz only calls ping()."""

    def __init__(self, error: Exception | None = None, delay_s: float = 0.0) -> None:
        self.error = error
        self.delay_s = delay_s

    async def ping(self) -> bool:
        await asyncio.sleep(self.delay_s)
        if self.error is not None:
            raise self.error
        return True


def use_session(session: FakeSession) -> None:
    async def override() -> AsyncIterator[FakeSession]:
        yield session

    app.dependency_overrides[get_db] = override


def use_redis(client: FakeRedis) -> None:
    app.dependency_overrides[get_redis] = lambda: client


@pytest.fixture(autouse=True)
def healthy_dependencies() -> Iterator[None]:
    # Every test starts with both dependencies up; each test breaks only the one it checks.
    use_session(FakeSession())
    use_redis(FakeRedis())
    yield
    app.dependency_overrides.clear()


def test_healthz_returns_ok() -> None:
    client = TestClient(app)

    response = client.get("/healthz")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_readyz_returns_ready_when_db_and_redis_answer() -> None:
    response = TestClient(app).get("/readyz")

    assert response.status_code == 200
    assert response.json() == {"status": "ready"}


def test_readyz_returns_503_without_error_details_when_db_fails() -> None:
    db_error_text = 'password authentication failed for user "seatrush"'
    use_session(FakeSession(error=OperationalError("SELECT 1", {}, Exception(db_error_text))))

    response = TestClient(app).get("/readyz")

    assert response.status_code == 503
    assert response.json() == {"status": "unready"}
    assert "seatrush" not in response.text


def test_readyz_returns_503_when_db_is_slow(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(health, "READINESS_DB_TIMEOUT_S", 0.05)
    use_session(FakeSession(delay_s=1.0))

    response = TestClient(app).get("/readyz")

    assert response.status_code == 503


def test_readyz_returns_503_without_error_details_when_redis_is_down() -> None:
    use_redis(FakeRedis(error=RedisConnectionError("Error 111 connecting to redis:6379")))

    response = TestClient(app).get("/readyz")

    assert response.status_code == 503
    assert response.json() == {"status": "unready"}
    assert "6379" not in response.text


def test_readyz_returns_503_when_redis_is_slow(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(health, "READINESS_DB_TIMEOUT_S", 0.05)
    use_redis(FakeRedis(delay_s=1.0))

    response = TestClient(app).get("/readyz")

    assert response.status_code == 503
