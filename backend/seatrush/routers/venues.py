from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from seatrush.core.database import get_db
from seatrush.routers.auth import current_user
from seatrush.schemas.venues import VenueCreate, VenueResponse
from seatrush.services.venues import create_venue

router = APIRouter(tags=["venues"])


# Any logged-in user for now. Must become organizers only before real users arrive (task 15).
@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=VenueResponse,
    dependencies=[Depends(current_user)],
)
async def create(body: VenueCreate, db: Annotated[AsyncSession, Depends(get_db)]) -> VenueResponse:
    return await create_venue(db, body)
