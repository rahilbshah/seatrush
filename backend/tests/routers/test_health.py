import asyncio
from collections.abc import AsyncIterator, Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from seatrush.core.database import get_db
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


def use_session(session: FakeSession) -> None:
    async def override() -> AsyncIterator[FakeSession]:
        yield session

    app.dependency_overrides[get_db] = override


@pytest.fixture(autouse=True)
def clear_overrides() -> Iterator[None]:
    yield
    app.dependency_overrides.clear()


def test_healthz_returns_ok() -> None:
    client = TestClient(app)

    response = client.get("/healthz")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_readyz_returns_ready_when_db_answers() -> None:
    use_session(FakeSession())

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
