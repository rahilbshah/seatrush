from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from seatrush.core.database import get_db
from seatrush.routers.auth import current_user
from seatrush.schemas.events import EventCreate, EventResponse
from seatrush.services.events import create_event

router = APIRouter(tags=["events"])


# Any logged-in user for now. Must become organizers only before real users arrive (task 15).
@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=EventResponse,
    dependencies=[Depends(current_user)],
)
async def create(body: EventCreate, db: Annotated[AsyncSession, Depends(get_db)]) -> EventResponse:
    return await create_event(db, body)
