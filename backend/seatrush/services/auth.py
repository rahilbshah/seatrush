import secrets

from redis.asyncio import Redis
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from seatrush.core.config import get_settings
from seatrush.core.errors import AppError
from seatrush.core.security import DUMMY_HASH, hash_password, verify_password
from seatrush.models.user import User
from seatrush.repositories.sessions import create as create_session
from seatrush.repositories.sessions import delete as delete_session
from seatrush.repositories.sessions import get_user_id
from seatrush.repositories.users import add, get_by_email, get_by_id, get_by_username
from seatrush.schemas.auth import LoginRequest, RegisterRequest


class EmailTaken(AppError):
    """Raised when the email is already taken."""

    status_code = 409
    code = "EMAIL_TAKEN"


class UsernameTaken(AppError):
    status_code = 409
    code = "USERNAME_TAKEN"


class InvalidCredentials(AppError):
    status_code = 401
    code = "INVALID_CREDENTIALS"


class NotAuthenticated(AppError):
    status_code = 401
    code = "NOT_AUTHENTICATED"


async def register_user(db: AsyncSession, data: RegisterRequest) -> User:
    """Register a new user in the database."""

    if await get_by_email(db, data.email) is not None:
        raise EmailTaken(f"Email {data.email} is already taken.")

    if await get_by_username(db, data.username) is not None:
        raise UsernameTaken(f"Username {data.username} is already taken.")

    password_hash = await hash_password(data.password)
    user = User(username=data.username, email=data.email, password=password_hash)
    add(db, user)
    try:
        await db.commit()
    except IntegrityError as e:
        await db.rollback()
        if await get_by_email(db, data.email) is not None:
            raise EmailTaken(f"Email {data.email} is already taken.") from e
        if await get_by_username(db, data.username) is not None:
            raise UsernameTaken(f"Username {data.username} is already taken.") from e
        raise
    return user


async def login(
    db: AsyncSession, redis: Redis, body: LoginRequest, old_session_id: str | None
) -> tuple[User, str]:
    """Authenticate a user with email and password."""
    user = await get_by_email(db, body.email)
    hashed = user.password if user is not None else DUMMY_HASH
    password_ok = await verify_password(body.password, hashed)
    if user is None or not password_ok:
        raise InvalidCredentials("Invalid email or password.")

    if old_session_id:
        await delete_session(redis, old_session_id)
    session_id = secrets.token_urlsafe(32)
    await create_session(redis, session_id, user.id, get_settings().session_ttl_seconds)
    return user, session_id


async def logout(redis: Redis, session_id: str | None) -> None:
    """Logout a user by deleting their session."""

    if session_id is not None:
        await delete_session(redis, session_id)


async def get_current_user(db: AsyncSession, redis: Redis, session_id: str | None) -> User:
    """Get the currently authenticated user based on the session ID."""
    if session_id is None:
        raise NotAuthenticated("Not logged in.")

    user_id = await get_user_id(redis, session_id)
    if user_id is None:
        raise NotAuthenticated("Not logged in.")

    user = await get_by_id(db, user_id)
    if user is None:
        await delete_session(redis, session_id)
        raise NotAuthenticated("Not logged in.")

    return user
