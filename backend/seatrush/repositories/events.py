from uuid import UUID

from sqlalchemy import func, insert, literal, select
from sqlalchemy.ext.asyncio import AsyncSession

from seatrush.models.event import Event
from seatrush.models.event_seat import EventSeat
from seatrush.models.event_section import EventSection
from seatrush.models.seat import Seat
from seatrush.models.section import Section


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
