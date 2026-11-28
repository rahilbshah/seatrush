import logging
import sys
from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from seatrush.core.config import get_settings


class Base(DeclarativeBase):
    """Parent class of every SQLAlchemy model; its metadata is what Alembic compares."""


logging.basicConfig(level=logging.INFO, stream=sys.stdout)
logger = logging.getLogger()


DATABASE_URL = get_settings().database_url

engine = create_async_engine(
    DATABASE_URL,
    echo=False,
    future=True,
    connect_args={"timeout": 5, "command_timeout": 2},
)
SessionLocal = async_sessionmaker(
    bind=engine, class_=AsyncSession, expire_on_commit=False, future=True
)


async def get_db() -> AsyncGenerator[AsyncSession]:
    """Get a database session."""
    async with SessionLocal() as session:
        yield session
