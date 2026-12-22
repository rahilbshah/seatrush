"""The rules the database itself must enforce for events, prices and event seats (task 16a)."""

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from seatrush.models.event import Event
from seatrush.models.event_seat import EventSeat
from seatrush.models.event_section import EventSection
from seatrush.models.seat import Seat
from seatrush.models.section import Section
from seatrush.models.venue import Venue

pytestmark = pytest.mark.anyio

SHOW = datetime(2027, 3, 5, 14, 30, tzinfo=UTC)


@dataclass
class Show:
    venue_id: uuid.UUID
    section_id: uuid.UUID
    seat_id: uuid.UUID
    event_id: uuid.UUID


def make_event(venue_id: uuid.UUID, sales_open_at: datetime = SHOW - timedelta(days=30)) -> Event:
    return Event(title="Live", venue_id=venue_id, starts_at=SHOW, sales_open_at=sales_open_at)


@pytest.fixture
async def show(db_session: AsyncSession) -> Show:
    """One event at a venue with one section and one seat; nothing priced or listed yet."""
    venue = Venue(name="Town Hall", city="Mumbai")
    db_session.add(venue)
    await db_session.flush()
    section = Section(name="Balcony", venue_id=venue.id)
    event = make_event(venue.id)
    db_session.add_all([section, event])
    await db_session.flush()
    seat = Seat(section_id=section.id, row="A", number=1)
    db_session.add(seat)
    await db_session.flush()
    return Show(venue.id, section.id, seat.id, event.id)


async def test_new_event_seats_start_as_available(db_session: AsyncSession, show: Show) -> None:
    event_seat = EventSeat(event_id=show.event_id, seat_id=show.seat_id)
    db_session.add(event_seat)
    await db_session.flush()
    await db_session.refresh(event_seat)

    assert event_seat.status == "available"


async def test_a_seat_is_listed_once_per_event_but_in_many_events(
    db_session: AsyncSession, show: Show
) -> None:
    second_show = make_event(show.venue_id)
    db_session.add(second_show)
    await db_session.flush()
    db_session.add_all(
        [
            EventSeat(event_id=show.event_id, seat_id=show.seat_id),
            EventSeat(event_id=second_show.id, seat_id=show.seat_id),
        ]
    )
    await db_session.flush()

    db_session.add(EventSeat(event_id=show.event_id, seat_id=show.seat_id))
    with pytest.raises(IntegrityError, match="uq_event_seat_event_id_seat_id"):
        await db_session.flush()


async def test_a_section_has_one_price_per_event(db_session: AsyncSession, show: Show) -> None:
    for price in (150_000, 200_000):
        db_session.add(
            EventSection(event_id=show.event_id, section_id=show.section_id, price_paise=price)
        )
    with pytest.raises(IntegrityError, match="uq_event_section_event_id_section_id"):
        await db_session.flush()


async def test_free_is_allowed_but_a_negative_price_is_refused(
    db_session: AsyncSession, show: Show
) -> None:
    price = EventSection(event_id=show.event_id, section_id=show.section_id, price_paise=0)
    db_session.add(price)
    await db_session.flush()

    price.price_paise = -1
    with pytest.raises(IntegrityError, match="ck_event_sections_price_non_negative"):
        await db_session.flush()


async def test_unknown_status_is_refused(db_session: AsyncSession, show: Show) -> None:
    db_session.add(EventSeat(event_id=show.event_id, seat_id=show.seat_id, status="avaliable"))
    with pytest.raises(IntegrityError, match="ck_event_seats_status_valid"):
        await db_session.flush()


async def test_sales_must_open_before_the_show_starts(db_session: AsyncSession, show: Show) -> None:
    db_session.add(make_event(show.venue_id, sales_open_at=SHOW))
    with pytest.raises(IntegrityError, match="ck_events_sales_open_before_start"):
        await db_session.flush()


async def test_deleting_a_venue_with_an_event_is_refused(
    db_session: AsyncSession, show: Show
) -> None:
    with pytest.raises(IntegrityError, match="events_venue_id_fkey"):
        await db_session.execute(delete(Venue).where(Venue.id == show.venue_id))


async def test_deleting_an_event_removes_its_prices_and_seats_only(
    db_session: AsyncSession, show: Show
) -> None:
    db_session.add_all(
        [
            EventSection(event_id=show.event_id, section_id=show.section_id, price_paise=100),
            EventSeat(event_id=show.event_id, seat_id=show.seat_id),
        ]
    )
    await db_session.flush()

    await db_session.execute(delete(Event).where(Event.id == show.event_id))

    assert await db_session.scalar(select(func.count()).select_from(EventSection)) == 0
    assert await db_session.scalar(select(func.count()).select_from(EventSeat)) == 0
    assert await db_session.scalar(select(func.count()).select_from(Seat)) == 1
