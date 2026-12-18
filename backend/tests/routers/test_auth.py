import asyncio
import os
from collections.abc import AsyncIterator, Iterator

import httpx2
import pytest
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from seatrush.core.database import get_db
from seatrush.main import app
from seatrush.models.user import User

pytestmark = pytest.mark.anyio

PLAIN_TEXT = "correct horse battery"


def signup(username: str = "rahil", email: str = "rahil@example.com") -> dict[str, str]:
    return {"username": username, "email": email, "password": PLAIN_TEXT}


def client() -> httpx2.AsyncClient:
    return httpx2.AsyncClient(transport=httpx2.ASGITransport(app=app), base_url="http://test")


@pytest.fixture(autouse=True)
def clear_overrides() -> Iterator[None]:
    yield
    app.dependency_overrides.clear()


@pytest.fixture
def use_test_session(db_session: AsyncSession) -> AsyncSession:
    """Requests use the test's session, so everything they write is rolled back after."""

    async def override() -> AsyncIterator[AsyncSession]:
        yield db_session

    app.dependency_overrides[get_db] = override
    return db_session


async def test_register_returns_201_with_the_user_and_never_the_password(
    use_test_session: AsyncSession,
) -> None:
    async with client() as c:
        response = await c.post("/auth/register", json=signup(email="Rahil@Example.COM"))

    assert response.status_code == 201
    body = response.json()
    assert set(body) == {"id", "username", "email", "created_at"}
    assert body["email"] == "rahil@example.com"  # stored and returned lowercased

    stored = await use_test_session.scalar(select(User).where(User.email == "rahil@example.com"))
    assert stored is not None
    assert stored.password.startswith("$argon2id$")  # only the hash is stored
    assert PLAIN_TEXT not in stored.password


async def test_second_signup_with_same_email_gets_409_email_taken(
    use_test_session: AsyncSession,
) -> None:
    async with client() as c:
        first = await c.post("/auth/register", json=signup())
        second = await c.post("/auth/register", json=signup(username="someone-else"))

    assert first.status_code == 201
    assert second.status_code == 409
    error = second.json()["error"]
    assert error["code"] == "EMAIL_TAKEN"
    assert "SQL" not in error["message"]


async def test_second_signup_with_same_username_gets_409_username_taken(
    use_test_session: AsyncSession,
) -> None:
    async with client() as c:
        first = await c.post("/auth/register", json=signup())
        second = await c.post("/auth/register", json=signup(email="other@example.com"))

    assert first.status_code == 201
    assert second.status_code == 409
    assert second.json()["error"]["code"] == "USERNAME_TAKEN"


@pytest.mark.parametrize(
    ("field", "value"),
    [("email", "not-an-email"), ("password", "short")],
)
async def test_invalid_signup_is_rejected_with_422(
    use_test_session: AsyncSession, field: str, value: str
) -> None:
    payload = signup() | {field: value}
    async with client() as c:
        response = await c.post("/auth/register", json=payload)

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


async def test_two_signups_with_same_email_at_the_same_time_give_one_201_and_one_409() -> None:
    """Real concurrency: two requests, two sessions, two connections, really committed.

    Rollback isolation can't be used here (one connection can't run two transactions at
    once), so this test commits for real and deletes its rows at the end.
    """
    email = "race@example.com"
    engine = create_async_engine(os.environ["DATABASE_URL"], poolclass=NullPool)
    sessions = async_sessionmaker(engine, expire_on_commit=False)

    async def separate_session_per_request() -> AsyncIterator[AsyncSession]:
        async with sessions() as session:
            yield session

    app.dependency_overrides[get_db] = separate_session_per_request

    async def post(username: str) -> int:
        async with client() as c:
            response = await c.post("/auth/register", json=signup(username=username, email=email))
        return response.status_code

    try:
        statuses = await asyncio.gather(post("racer-one"), post("racer-two"))

        assert sorted(statuses) == [201, 409]
        async with sessions() as session:
            count = len((await session.scalars(select(User).where(User.email == email))).all())
        assert count == 1
    finally:
        async with sessions() as session:
            await session.execute(delete(User).where(User.email == email))
            await session.commit()
        await engine.dispose()
