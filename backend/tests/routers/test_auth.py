import asyncio
import os
from collections.abc import AsyncIterator, Iterator

import httpx2
import pytest
from redis.asyncio import Redis
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from seatrush.core.config import get_settings
from seatrush.core.database import get_db
from seatrush.core.redis import get_redis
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
def use_test_redis(redis_client: Redis) -> Redis:
    """Requests use the test's Redis client; the conftest fixture empties Redis after."""
    app.dependency_overrides[get_redis] = lambda: redis_client
    return redis_client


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


# --- login / logout (task 10c) ---

LOGIN = {"email": "rahil@example.com", "password": PLAIN_TEXT}


def error_without_request_id(response: httpx2.Response) -> dict[str, str]:
    error = dict(response.json()["error"])
    error.pop("request_id")  # random per request
    return error


async def test_login_sets_an_httponly_cookie_and_stores_the_session_in_redis(
    use_test_session: AsyncSession, use_test_redis: Redis
) -> None:
    async with client() as c:
        registered = await c.post("/auth/register", json=signup())
        response = await c.post("/auth/login", json=LOGIN)

    assert response.status_code == 200
    assert response.json() == registered.json()  # the same UserResponse, no password

    cookie = response.headers["set-cookie"]
    assert "HttpOnly" in cookie
    assert "SameSite=lax" in cookie
    assert f"Max-Age={get_settings().session_ttl_seconds}" in cookie
    assert "Secure" not in cookie  # only in production

    session_id = response.cookies["session_id"]
    assert len(session_id) >= 43  # token_urlsafe(32): 256 random bits (ADR-0003: at least 64)
    assert await use_test_redis.get(f"session:{session_id}") == registered.json()["id"]
    ttl = await use_test_redis.ttl(f"session:{session_id}")
    assert 0 < ttl <= get_settings().session_ttl_seconds


async def test_wrong_password_and_unknown_email_get_the_same_401(
    use_test_session: AsyncSession, use_test_redis: Redis
) -> None:
    async with client() as c:
        await c.post("/auth/register", json=signup())
        wrong_password = await c.post("/auth/login", json=LOGIN | {"password": "not-it"})
        unknown_email = await c.post("/auth/login", json=LOGIN | {"email": "who@example.com"})

    assert wrong_password.status_code == unknown_email.status_code == 401
    assert error_without_request_id(wrong_password) == error_without_request_id(unknown_email)
    assert error_without_request_id(wrong_password)["code"] == "INVALID_CREDENTIALS"
    assert "set-cookie" not in wrong_password.headers
    assert await use_test_redis.keys("session:*") == []


async def test_logging_in_again_replaces_the_old_session(
    use_test_session: AsyncSession, use_test_redis: Redis
) -> None:
    """Session fixation: an ID that existed before login must not survive it (ADR-0003)."""
    async with client() as c:
        await c.post("/auth/register", json=signup())
        first = (await c.post("/auth/login", json=LOGIN)).cookies["session_id"]
        second = (await c.post("/auth/login", json=LOGIN)).cookies["session_id"]

    assert first != second
    assert await use_test_redis.exists(f"session:{first}") == 0
    assert await use_test_redis.exists(f"session:{second}") == 1


async def test_logout_deletes_the_session_and_clears_the_cookie(
    use_test_session: AsyncSession, use_test_redis: Redis
) -> None:
    async with client() as c:
        await c.post("/auth/register", json=signup())
        session_id = (await c.post("/auth/login", json=LOGIN)).cookies["session_id"]
        response = await c.post("/auth/logout")

    assert response.status_code == 204
    assert await use_test_redis.exists(f"session:{session_id}") == 0  # a copied cookie is dead
    assert "Max-Age=0" in response.headers["set-cookie"]


async def test_logout_without_a_session_is_not_an_error(use_test_redis: Redis) -> None:
    async with client() as c:
        response = await c.post("/auth/logout")

    assert response.status_code == 204


# --- who's logged in: GET /auth/me (task 10d) ---


async def test_me_returns_the_logged_in_user(
    use_test_session: AsyncSession, use_test_redis: Redis
) -> None:
    async with client() as c:
        registered = await c.post("/auth/register", json=signup())
        await c.post("/auth/login", json=LOGIN)
        response = await c.get("/auth/me")

    assert response.status_code == 200
    assert response.json() == registered.json()


@pytest.mark.parametrize("cookie", [None, "made-up-session-id"])
async def test_me_without_a_real_session_gets_401(
    use_test_redis: Redis, cookie: str | None
) -> None:
    async with client() as c:
        if cookie is not None:
            c.cookies.set("session_id", cookie)
        response = await c.get("/auth/me")

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "NOT_AUTHENTICATED"


async def test_me_after_logout_gets_401(
    use_test_session: AsyncSession, use_test_redis: Redis
) -> None:
    async with client() as c:
        await c.post("/auth/register", json=signup())
        session_id = (await c.post("/auth/login", json=LOGIN)).cookies["session_id"]
        await c.post("/auth/logout")
        c.cookies.set("session_id", session_id)  # someone kept a copy of the cookie
        response = await c.get("/auth/me")

    assert response.status_code == 401


async def test_deleting_the_session_in_redis_locks_the_user_out_on_the_next_request(
    use_test_session: AsyncSession, use_test_redis: Redis
) -> None:
    """The point of ADR-0003: a ban is one Redis delete, and it works at once."""
    async with client() as c:
        await c.post("/auth/register", json=signup())
        session_id = (await c.post("/auth/login", json=LOGIN)).cookies["session_id"]
        assert (await c.get("/auth/me")).status_code == 200

        await use_test_redis.delete(f"session:{session_id}")  # the "ban"
        response = await c.get("/auth/me")

    assert response.status_code == 401


async def test_session_of_a_deleted_user_gets_401_and_is_removed(
    use_test_session: AsyncSession, use_test_redis: Redis
) -> None:
    async with client() as c:
        await c.post("/auth/register", json=signup())
        session_id = (await c.post("/auth/login", json=LOGIN)).cookies["session_id"]

        user = await use_test_session.scalar(select(User).where(User.email == LOGIN["email"]))
        await use_test_session.delete(user)
        await use_test_session.flush()
        response = await c.get("/auth/me")

    assert response.status_code == 401
    assert await use_test_redis.exists(f"session:{session_id}") == 0
