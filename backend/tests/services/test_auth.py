import pytest
from redis.asyncio import Redis
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from seatrush.core.errors import AppError
from seatrush.core.security import DUMMY_HASH
from seatrush.models.user import User
from seatrush.repositories import users
from seatrush.schemas.auth import LoginRequest, RegisterRequest
from seatrush.services import auth
from seatrush.services.auth import EmailTaken, InvalidCredentials, login, register_user

pytestmark = pytest.mark.anyio

PLAIN_TEXT = "correct horse battery"


def request(username: str, email: str = "taken@example.com") -> RegisterRequest:
    return RegisterRequest(username=username, email=email, password=PLAIN_TEXT)


async def test_request_that_raced_past_the_email_check_still_gets_email_taken(
    db_session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Forces the race every time: the check says "free", but the row already exists, so
    the unique index rejects the insert at commit(). That must become EmailTaken, not a 500.
    """
    await register_user(db_session, request("first"))

    calls = 0

    async def first_check_sees_nothing(session: AsyncSession, email: str) -> User | None:
        # Only the up-front check is fooled; any later lookup sees the real table.
        nonlocal calls
        calls += 1
        return None if calls == 1 else await users.get_by_email(session, email)

    monkeypatch.setattr(auth, "get_by_email", first_check_sees_nothing)

    with pytest.raises(EmailTaken):
        await register_user(db_session, request("second"))

    # The failed transaction was rolled back, so the session still works.
    count = await db_session.scalar(
        select(func.count()).select_from(User).where(User.email == "taken@example.com")
    )
    assert count == 1


async def test_unexplained_duplicate_error_is_never_reported_as_success(
    db_session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    """If commit() fails and the follow-up lookups can't say why, the new user was not
    saved, so register_user must raise, never return that unsaved user as a success.
    """
    await register_user(db_session, request("first"))

    async def sees_nothing(session: AsyncSession, value: str) -> None:
        return None

    monkeypatch.setattr(auth, "get_by_email", sees_nothing)
    monkeypatch.setattr(auth, "get_by_username", sees_nothing)

    with pytest.raises((AppError, IntegrityError)):
        await register_user(db_session, request("second"))


async def test_unknown_email_still_runs_one_password_check_against_the_dummy_hash(
    db_session: AsyncSession, redis_client: Redis, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Login must cost the same whether the email exists or not, or response times reveal
    which emails have accounts (OWASP Authentication Cheat Sheet). Timing is too noisy to
    assert in CI, so this checks the cause: argon2 runs exactly once, on DUMMY_HASH.
    """
    checked: list[str] = []

    async def record(plain: str, hashed: str) -> bool:
        checked.append(hashed)
        return False

    monkeypatch.setattr(auth, "verify_password", record)
    unknown_email = LoginRequest(email="nobody@example.com", password=PLAIN_TEXT)

    with pytest.raises(InvalidCredentials):
        await login(db_session, redis_client, unknown_email, None)

    assert checked == [DUMMY_HASH]
