from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from seatrush.core.database import get_db
from seatrush.core.pagination import PageParams
from seatrush.routers.auth import current_user
from seatrush.schemas.events import EventCreate, EventDetail, EventList, EventResponse, SeatMap
from seatrush.services.events import create_event, event_detail, list_events, seat_map

router = APIRouter(tags=["events"])

Db = Annotated[AsyncSession, Depends(get_db)]


# Any logged-in user for now. Must become organizers only before real users arrive (task 15).
@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=EventResponse,
    dependencies=[Depends(current_user)],
)
async def create(body: EventCreate, db: Db) -> EventResponse:
    return await create_event(db, body)


# The reads below are public: fans browse without logging in.
@router.get("", response_model=EventList)
async def index(db: Db, page: Annotated[PageParams, Query()]) -> EventList:
    return await list_events(db, page)


@router.get("/{event_id}", response_model=EventDetail)
async def detail(event_id: UUID, db: Db) -> EventDetail:
    return await event_detail(db, event_id)


# Per section, not per event: a whole stadium is 4.7 MB of JSON, one section 0.23 MB (task 17).
@router.get("/{event_id}/sections/{section_id}/seats", response_model=SeatMap)
async def section_seats(event_id: UUID, section_id: UUID, db: Db) -> SeatMap:
    return await seat_map(db, event_id, section_id)
