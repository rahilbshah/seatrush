from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from seatrush.core.database import get_db
from seatrush.schemas.auth import RegisterRequest, UserResponse
from seatrush.services.auth import register_user

router = APIRouter(tags=["auth"])


@router.post("/register", status_code=status.HTTP_201_CREATED, response_model=UserResponse)
async def register(
    body: RegisterRequest, db: Annotated[AsyncSession, Depends(get_db)]
) -> UserResponse:
    user = await register_user(db, body)
    return UserResponse.model_validate(user)
