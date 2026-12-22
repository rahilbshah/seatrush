from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from seatrush.core.database import get_db
from seatrush.routers.auth import CurrentUser
from seatrush.schemas.orders import OrderCreate, OrderResponse
from seatrush.services.orders import create_order

router = APIRouter(tags=["orders"])


@router.post("", status_code=status.HTTP_201_CREATED, response_model=OrderResponse)
async def create(
    body: OrderCreate, user: CurrentUser, db: Annotated[AsyncSession, Depends(get_db)]
) -> OrderResponse:
    return await create_order(db, user.id, body)
