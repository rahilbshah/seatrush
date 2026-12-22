from sqlalchemy.ext.asyncio import AsyncSession

from seatrush.core.errors import AppError
from seatrush.models.event import Event
from seatrush.models.event_section import EventSection
from seatrush.repositories.events import (
    add_event,
    add_prices,
    copy_venue_seats,
    count_event_seats,
)
from seatrush.repositories.venues import get_by_id as get_venue
from seatrush.repositories.venues import get_section_ids
from seatrush.schemas.events import EventCreate, EventResponse


class VenueNotFound(AppError):
    status_code = 404
    code = "VENUE_NOT_FOUND"


class PricesDoNotMatchSections(AppError):
    status_code = 422
    code = "PRICES_DO_NOT_MATCH_SECTIONS"


async def create_event(db: AsyncSession, data: EventCreate) -> EventResponse:
    """Create an event, price its sections and put every seat on sale, in one transaction."""
    if await get_venue(db, data.venue_id) is None:
        raise VenueNotFound(f"Venue {data.venue_id} does not exist.")

    # A section without a price could never be sold; a price for another venue's section is a bug.
    if {price.section_id for price in data.prices} != await get_section_ids(db, data.venue_id):
        raise PricesDoNotMatchSections("Give exactly one price for every section of the venue.")

    event = Event(
        title=data.title,
        venue_id=data.venue_id,
        starts_at=data.starts_at,
        sales_open_at=data.sales_open_at,
    )
    await add_event(db, event)
    await add_prices(
        db,
        [
            EventSection(event_id=event.id, section_id=p.section_id, price_paise=p.price_paise)
            for p in data.prices
        ],
    )
    await copy_venue_seats(db, event.id, data.venue_id)
    seat_count = await count_event_seats(db, event.id)

    # The only commit: if anything above fails, nothing is saved.
    await db.commit()
    return EventResponse(
        id=event.id,
        title=event.title,
        venue_id=event.venue_id,
        starts_at=event.starts_at,
        sales_open_at=event.sales_open_at,
        created_at=event.created_at,
        prices=data.prices,
        seat_count=seat_count,
    )
