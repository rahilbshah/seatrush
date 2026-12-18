import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from seatrush.core.errors import AppError
from seatrush.models.user import User
from seatrush.repositories import users
from seatrush.schemas.auth import RegisterRequest
from seatrush.services import auth
from seatrush.services.auth import EmailTaken, register_user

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
