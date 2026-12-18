from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from seatrush.core.errors import AppError
from seatrush.core.security import hash_password
from seatrush.models.user import User
from seatrush.repositories.users import add, get_by_email, get_by_username
from seatrush.schemas.auth import RegisterRequest


class EmailTaken(AppError):
    """Raised when the email is already taken."""

    status_code = 409
    code = "EMAIL_TAKEN"


class UsernameTaken(AppError):
    status_code = 409
    code = "USERNAME_TAKEN"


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
