import uuid

import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from seatrush.models.user import User

pytestmark = pytest.mark.anyio


def make_user(email: str = "fan@example.com") -> User:
    return User(username=email.split("@")[0], email=email, password="not-a-real-hash")  # noqa: S106


async def test_database_fills_in_id_and_timestamps(db_session: AsyncSession) -> None:
    user = make_user()
    db_session.add(user)
    await db_session.flush()
    await db_session.refresh(user)

    assert isinstance(user.id, uuid.UUID)
    assert user.created_at.tzinfo is not None
    assert user.updated_at.tzinfo is not None


async def test_email_must_be_unique(db_session: AsyncSession) -> None:
    db_session.add(make_user("same@example.com"))
    await db_session.flush()
    db_session.add(make_user("same@example.com"))

    with pytest.raises(IntegrityError):
        await db_session.flush()


# The isolation proof: both runs insert the same email and commit. If the first run's
# commit leaked into the database, the second run would hit the unique constraint.
@pytest.mark.parametrize("run", [1, 2])
async def test_committed_rows_do_not_leak_into_the_next_test(
    db_session: AsyncSession, run: int
) -> None:
    db_session.add(make_user("leak-check@example.com"))
    await db_session.commit()

    count = await db_session.scalar(select(func.count()).select_from(User))
    assert count == 1
