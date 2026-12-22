from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from seatrush.models.section import Section
from seatrush.models.venue import Venue
from seatrush.repositories.venues import SeatRow, add_sections, add_venue, insert_seats
from seatrush.schemas.venues import SectionResponse, VenueCreate, VenueResponse


def build_seats(section_id: UUID, rows: int, seats_per_row: int) -> list[SeatRow]:
    """Every seat of one section: rows A, B, C..., and in each row the numbers 1, 2, 3...

    build_seats(id, rows=2, seats_per_row=3) returns A1, A2, A3, B1, B2, B3.
    """
    seats: list[SeatRow] = []
    for row in range(rows):
        row_letter = chr(ord("A") + row)
        for number in range(1, seats_per_row + 1):
            seats.append(SeatRow(section_id=section_id, row=row_letter, number=number))
    return seats


async def create_venue(db: AsyncSession, data: VenueCreate) -> VenueResponse:
    """Create a venue with its sections and all their seats, in one transaction."""
    venue = Venue(name=data.name, city=data.city)
    await add_venue(db, venue)

    sections = [Section(name=section.name, venue_id=venue.id) for section in data.sections]
    await add_sections(db, sections)

    seats: list[SeatRow] = []
    summaries: list[SectionResponse] = []
    for section, spec in zip(sections, data.sections, strict=True):
        section_seats = build_seats(section.id, spec.rows, spec.seats_per_row)
        seats.extend(section_seats)
        summaries.append(
            SectionResponse(id=section.id, name=section.name, seat_count=len(section_seats))
        )
    await insert_seats(db, seats)

    # The only commit: if anything above fails, nothing is saved.
    await db.commit()
    return VenueResponse(
        id=venue.id,
        name=venue.name,
        city=venue.city,
        created_at=venue.created_at,
        sections=summaries,
    )
