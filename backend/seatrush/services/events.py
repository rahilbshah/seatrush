from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from seatrush.core.errors import AppError
from seatrush.core.pagination import PageParams
from seatrush.models.event import Event
from seatrush.models.event_section import EventSection
from seatrush.models.venue import Venue
from seatrush.repositories.events import (
    add_event,
    add_prices,
    copy_venue_seats,
    count_event_seats,
    count_upcoming,
    get_priced_sections,
    get_seat_map,
    get_with_venue,
    has_section,
    list_upcoming,
)
from seatrush.repositories.venues import get_by_id as get_venue
from seatrush.repositories.venues import get_section_ids
from seatrush.schemas.events import (
    EventCreate,
    EventDetail,
    EventList,
    EventResponse,
    EventSummary,
    PricedSection,
    SeatMap,
    SeatOnMap,
    VenueSummary,
)


class VenueNotFound(AppError):
    status_code = 404
    code = "VENUE_NOT_FOUND"


class PricesDoNotMatchSections(AppError):
    status_code = 422
    code = "PRICES_DO_NOT_MATCH_SECTIONS"


class EventNotFound(AppError):
    status_code = 404
    code = "EVENT_NOT_FOUND"


class SectionNotFound(AppError):
    status_code = 404
    code = "SECTION_NOT_FOUND"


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


def _summary(event: Event, venue: Venue) -> EventSummary:
    return EventSummary(
        id=event.id,
        title=event.title,
        starts_at=event.starts_at,
        sales_open_at=event.sales_open_at,
        venue=VenueSummary(id=venue.id, name=venue.name, city=venue.city),
    )


async def list_events(db: AsyncSession, page: PageParams) -> EventList:
    rows = await list_upcoming(db, limit=page.page_size, offset=page.offset)
    return EventList(
        items=[_summary(event, venue) for event, venue in rows],
        page=page.page,
        page_size=page.page_size,
        total=await count_upcoming(db),
    )


async def event_detail(db: AsyncSession, event_id: UUID) -> EventDetail:
    found = await get_with_venue(db, event_id)
    if found is None:
        raise EventNotFound(f"Event {event_id} does not exist.")
    sections = [
        PricedSection(section_id=section.id, name=section.name, price_paise=price)
        for section, price in await get_priced_sections(db, event_id)
    ]
    return EventDetail(**_summary(*found).model_dump(), sections=sections)


async def seat_map(db: AsyncSession, event_id: UUID, section_id: UUID) -> SeatMap:
    # Also covers an event that doesn't exist: it has no sections.
    if not await has_section(db, event_id, section_id):
        raise SectionNotFound("This event has no such section.")
    seats = [
        SeatOnMap.model_validate({"seat_id": seat_id, "row": row, "number": number, "status": st})
        for seat_id, row, number, st in await get_seat_map(db, event_id, section_id)
    ]
    return SeatMap(event_id=event_id, section_id=section_id, seats=seats)
