from functools import lru_cache

import redis.asyncio as redis

from seatrush.core.config import get_settings


@lru_cache
def get_redis_client() -> redis.Redis:
    """Get a Redis client instance."""
    settings = get_settings()
    return redis.from_url(
        settings.redis_url,
        decode_responses=True,
        socket_timeout=5,
        socket_connect_timeout=2,
    )


def get_redis() -> redis.Redis:
    """Get a Redis client instance."""
    return get_redis_client()
