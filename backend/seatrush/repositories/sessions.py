from uuid import UUID

from redis.asyncio import Redis

KEY = "session:{}"


async def create(redis: Redis, session_id: str, user_id: UUID, expires_in: int) -> None:
    key = KEY.format(session_id)
    await redis.set(key, str(user_id), ex=expires_in)


async def get_user_id(redis: Redis, session_id: str) -> UUID | None:
    key = KEY.format(session_id)
    user_id = await redis.get(key)
    if user_id is None:
        return None
    if isinstance(user_id, bytes):
        user_id = user_id.decode()
    return UUID(user_id)


async def delete(redis: Redis, session_id: str) -> None:
    key = KEY.format(session_id)
    await redis.delete(key)
