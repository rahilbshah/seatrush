from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from seatrush.models.user import User


async def get_by_email(db: AsyncSession, email: str) -> User | None:
    """Retrieve a user by email."""
    stmt = select(User).where(User.email == email)
    result = await db.execute(stmt)
    return result.scalar_one_or_none()


async def get_by_username(db: AsyncSession, username: str) -> User | None:
    """Retrieve a user by username."""
    stmt = select(User).where(User.username == username)
    result = await db.execute(stmt)
    return result.scalar_one_or_none()


def add(db: AsyncSession, user: User) -> User:
    """Add a new user to the database."""
    db.add(user)
    return user


async def get_by_id(db: AsyncSession, user_id: UUID) -> User | None:
    """Retrieve a user by ID."""
    stmt = select(User).where(User.id == user_id)
    result = await db.execute(stmt)
    return result.scalar_one_or_none()
