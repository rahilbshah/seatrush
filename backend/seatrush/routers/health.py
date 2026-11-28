import asyncio
import logging
from typing import Annotated

import redis.asyncio as redis
from fastapi import APIRouter, Depends, Response, status
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from seatrush.core.database import get_db
from seatrush.core.redis import get_redis

logger = logging.getLogger(__name__)
router = APIRouter(tags=["health"])

READINESS_DB_TIMEOUT_S = 2.0


@router.get("/healthz")
async def healthz() -> dict[str, str]:
    """Liveness: the process is up. Never checks dependencies, so a DB outage
    doesn't make the orchestrator restart every container."""
    return {"status": "ok"}


@router.get("/readyz")
async def readyz(
    response: Response,
    session: Annotated[AsyncSession, Depends(get_db)],
    redis_client: Annotated[redis.Redis, Depends(get_redis)],
) -> dict[str, str]:
    """Readiness: dependencies are reachable, so this instance can take traffic.
    A 503 makes the load balancer stop routing here until it passes again; it does
    not restart the container (that is liveness, /healthz)."""
    try:
        async with asyncio.timeout(READINESS_DB_TIMEOUT_S):
            await session.execute(text("SELECT 1"))
    except (SQLAlchemyError, OSError, TimeoutError):
        logger.warning("Readiness check failed: database unreachable", exc_info=True)
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return {"status": "unready"}

    try:
        async with asyncio.timeout(READINESS_DB_TIMEOUT_S):
            await redis_client.ping()
    except (redis.RedisError, OSError, TimeoutError):
        logger.warning("Readiness check failed: Redis unreachable", exc_info=True)
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return {"status": "unready"}
    return {"status": "ready"}
