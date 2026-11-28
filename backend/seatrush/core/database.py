from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from seatrush.core.config import get_settings

engine = create_async_engine(
    get_settings().database_url,
    connect_args={"timeout": 5, "command_timeout": 2},
)
SessionLocal = async_sessionmaker(
    bind=engine, class_=AsyncSession, expire_on_commit=False, future=True
)


async def get_db() -> AsyncGenerator[AsyncSession]:
    """Get a database session."""
    async with SessionLocal() as session:
        yield session
