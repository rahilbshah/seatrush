"""The rules the database itself must enforce for venues, sections and seats (task 14)."""

import uuid
from collections.abc import Callable

import pytest
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from seatrush.models.seat import Seat
from seatrush.models.section import Section
from seatrush.models.venue import Venue

pytestmark = pytest.mark.anyio


async def add_venue(session: AsyncSession, city: str = "Mumbai") -> Venue:
    venue = Venue(name="Town Hall", city=city)
    session.add(venue)
    await session.flush()
    return venue


async def add_section(session: AsyncSession, venue: Venue, name: str = "Balcony") -> Section:
    section = Section(name=name, venue_id=venue.id)
    session.add(section)
    await session.flush()
    return section


async def test_same_section_name_is_refused_within_one_venue_only(
    db_session: AsyncSession,
) -> None:
    mumbai = await add_venue(db_session, "Mumbai")
    pune = await add_venue(db_session, "Pune")
    await add_section(db_session, mumbai)
    await add_section(db_session, pune)

    with pytest.raises(IntegrityError, match="uq_section_venue_id_name"):
        await add_section(db_session, mumbai)


async def test_same_seat_is_refused_within_one_section_only(db_session: AsyncSession) -> None:
    venue = await add_venue(db_session)
    balcony = await add_section(db_session, venue, "Balcony")
    stalls = await add_section(db_session, venue, "Stalls")
    db_session.add_all(
        [
            Seat(section_id=balcony.id, row="A", number=12),
            Seat(section_id=balcony.id, row="A", number=13),
            Seat(section_id=balcony.id, row="B", number=12),
            Seat(section_id=stalls.id, row="A", number=12),
        ]
    )
    await db_session.flush()

    db_session.add(Seat(section_id=balcony.id, row="A", number=12))
    with pytest.raises(IntegrityError, match="uq_seat_section_id_row_number"):
        await db_session.flush()


@pytest.mark.parametrize(
    "orphan",
    [
        pytest.param(lambda: Section(name="Balcony", venue_id=uuid.uuid4()), id="section"),
        pytest.param(lambda: Seat(row="A", number=1, section_id=uuid.uuid4()), id="seat"),
    ],
)
async def test_a_section_or_seat_without_a_real_parent_is_refused(
    db_session: AsyncSession, orphan: Callable[[], Section | Seat]
) -> None:
    db_session.add(orphan())
    with pytest.raises(IntegrityError, match="violates foreign key constraint"):
        await db_session.flush()


async def test_deleting_a_venue_deletes_its_sections_and_seats(db_session: AsyncSession) -> None:
    venue = await add_venue(db_session)
    section = await add_section(db_session, venue)
    db_session.add(Seat(section_id=section.id, row="A", number=1))
    await db_session.flush()

    await db_session.execute(delete(Venue).where(Venue.id == venue.id))

    assert await db_session.scalar(select(func.count()).select_from(Section)) == 0
    assert await db_session.scalar(select(func.count()).select_from(Seat)) == 0
