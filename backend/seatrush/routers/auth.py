from typing import Annotated

from fastapi import APIRouter, Cookie, Depends, Response, status
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from seatrush.core.config import get_settings
from seatrush.core.database import get_db
from seatrush.core.redis import get_redis
from seatrush.models.user import User
from seatrush.schemas.auth import LoginRequest, RegisterRequest, UserResponse
from seatrush.services.auth import get_current_user, register_user
from seatrush.services.auth import login as login_user
from seatrush.services.auth import logout as logout_user

router = APIRouter(tags=["auth"])

SESSION_COOKIE = "session_id"


def get_session_id_from_cookie(
    session_id: Annotated[str | None, Cookie()] = None,
) -> str | None:
    """Get the session ID from the cookie."""
    return session_id


async def current_user(
    db: Annotated[AsyncSession, Depends(get_db)],
    redis: Annotated[Redis, Depends(get_redis)],
    session_id: Annotated[str | None, Depends(get_session_id_from_cookie)] = None,
) -> User:
    return await get_current_user(db, redis, session_id)


CurrentUser = Annotated[User, Depends(current_user)]


@router.post("/register", status_code=status.HTTP_201_CREATED, response_model=UserResponse)
async def register(
    body: RegisterRequest, db: Annotated[AsyncSession, Depends(get_db)]
) -> UserResponse:
    user = await register_user(db, body)
    return UserResponse.model_validate(user)


@router.post("/login", status_code=status.HTTP_200_OK, response_model=UserResponse)
async def login(
    body: LoginRequest,
    response: Response,
    db: Annotated[AsyncSession, Depends(get_db)],
    redis: Annotated[Redis, Depends(get_redis)],
    old_session_id: Annotated[str | None, Depends(get_session_id_from_cookie)] = None,
) -> UserResponse:
    user, new_session_id = await login_user(db, redis, body, old_session_id)
    settings = get_settings()
    response.set_cookie(
        SESSION_COOKIE,
        new_session_id,
        max_age=settings.session_ttl_seconds,
        httponly=True,
        secure=settings.environment == "production",
        samesite="lax",
    )
    return UserResponse.model_validate(user)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    response: Response,
    redis: Annotated[Redis, Depends(get_redis)],
    session_id: Annotated[str | None, Depends(get_session_id_from_cookie)] = None,
) -> None:
    await logout_user(redis, session_id)
    response.delete_cookie(SESSION_COOKIE, httponly=True, samesite="lax")


@router.get("/me", status_code=status.HTTP_200_OK, response_model=UserResponse)
async def me(
    user: CurrentUser,
) -> UserResponse:
    return UserResponse.model_validate(user)
