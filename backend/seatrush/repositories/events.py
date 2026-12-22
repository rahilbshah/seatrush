from uuid import UUID

from sqlalchemy import func, insert, literal, select
from sqlalchemy.ext.asyncio import AsyncSession

from seatrush.models.event import Event
from seatrush.models.event_seat import EventSeat
from seatrush.models.event_section import EventSection
from seatrush.models.seat import Seat
from seatrush.models.section import Section
from seatrush.models.venue import Venue


async def add_event(db: AsyncSession, event: Event) -> None:
    """Save the event without committing; Postgres fills in its id."""
    db.add(event)
    await db.flush()


async def add_prices(db: AsyncSession, prices: list[EventSection]) -> None:
    """Save the price of each section without committing."""
    db.add_all(prices)
    await db.flush()


async def copy_venue_seats(db: AsyncSession, event_id: UUID, venue_id: UUID) -> None:
    """Put every seat of the venue on sale for this event: one event_seats row per seat.

    Must be one INSERT ... SELECT, so the seats never travel to Python and back.
    """
    venue_seats = (
        select(literal(event_id), Seat.id)
        .join(Section, Section.id == Seat.section_id)
        .where(Section.venue_id == venue_id)
    )
    await db.execute(insert(EventSeat).from_select(["event_id", "seat_id"], venue_seats))


async def count_event_seats(db: AsyncSession, event_id: UUID) -> int:
    stmt = select(func.count()).select_from(EventSeat).where(EventSeat.event_id == event_id)
    return await db.scalar(stmt) or 0


async def list_upcoming(db: AsyncSession, limit: int, offset: int) -> list[tuple[Event, Venue]]:
    """Events that haven't started, soonest first. The id breaks ties, so pages never overlap."""
    stmt = (
        select(Event, Venue)
        .join(Venue, Venue.id == Event.venue_id)
        .where(Event.starts_at > func.now())
        .order_by(Event.starts_at, Event.id)
        .limit(limit)
        .offset(offset)
    )
    return [(event, venue) for event, venue in await db.execute(stmt)]


async def count_upcoming(db: AsyncSession) -> int:
    stmt = select(func.count()).select_from(Event).where(Event.starts_at > func.now())
    return await db.scalar(stmt) or 0


async def get_with_venue(db: AsyncSession, event_id: UUID) -> tuple[Event, Venue] | None:
    stmt = select(Event, Venue).join(Venue, Venue.id == Event.venue_id).where(Event.id == event_id)
    row = (await db.execute(stmt)).one_or_none()
    return (row[0], row[1]) if row else None


async def get_priced_sections(db: AsyncSession, event_id: UUID) -> list[tuple[Section, int]]:
    """Each section of the event with its price, by section name."""
    stmt = (
        select(Section, EventSection.price_paise)
        .join(EventSection, EventSection.section_id == Section.id)
        .where(EventSection.event_id == event_id)
        .order_by(Section.name)
    )
    return [(section, price) for section, price in await db.execute(stmt)]


async def has_section(db: AsyncSession, event_id: UUID, section_id: UUID) -> bool:
    stmt = select(EventSection.id).where(
        EventSection.event_id == event_id, EventSection.section_id == section_id
    )
    return await db.scalar(stmt) is not None


async def get_seat_map(
    db: AsyncSession, event_id: UUID, section_id: UUID
) -> list[tuple[UUID, str, int, str]]:
    """The seats of one section for this event, as (seat id, row, number, status).

    Ordered by row, then number: A1, A2, ... B1, B2, ...
    """
    stmt = (
        select(Seat.id, Seat.row, Seat.number, EventSeat.status)
        .join(Seat, Seat.id == EventSeat.seat_id)
        .where(EventSeat.event_id == event_id, Seat.section_id == section_id)
        .order_by(Seat.row, Seat.number)
    )
    return [
        (seat_id, row, number, status) for seat_id, row, number, status in await db.execute(stmt)
    ]
