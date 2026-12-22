from typing import TypedDict
from uuid import UUID

from sqlalchemy import insert, select
from sqlalchemy.ext.asyncio import AsyncSession

from seatrush.models.seat import Seat
from seatrush.models.section import Section
from seatrush.models.venue import Venue


class SeatRow(TypedDict):
    section_id: UUID
    row: str
    number: int


async def add_venue(db: AsyncSession, venue: Venue) -> None:
    """Save the venue without committing; Postgres fills in its id."""
    db.add(venue)
    await db.flush()


async def add_sections(db: AsyncSession, sections: list[Section]) -> None:
    """Save the sections without committing; Postgres fills in their ids."""
    db.add_all(sections)
    await db.flush()


async def insert_seats(db: AsyncSession, seats: list[SeatRow]) -> None:
    """Insert many seats at once. add_all() sends one statement per seat: 6.4 s for 50,000
    seats, against 0.4 s for this (measured in task 15)."""
    await db.execute(insert(Seat), seats)


async def get_by_id(db: AsyncSession, venue_id: UUID) -> Venue | None:
    return await db.get(Venue, venue_id)


async def get_section_ids(db: AsyncSession, venue_id: UUID) -> set[UUID]:
    result = await db.scalars(select(Section.id).where(Section.venue_id == venue_id))
    return set(result)
