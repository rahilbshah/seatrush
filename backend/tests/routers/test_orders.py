"""POST /orders, one buyer at a time. Buyers at the same moment are task 19 and Phase 3."""

import uuid
from collections.abc import AsyncIterator, Iterator
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

import httpx2
import pytest
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from seatrush.core.database import get_db
from seatrush.main import app
from seatrush.models.event_seat import EventSeat, SeatStatus
from seatrush.models.event_section import EventSection
from seatrush.models.order import Order
from seatrush.models.seat import Seat
from seatrush.models.ticket import Ticket
from seatrush.models.user import User
from seatrush.routers.auth import current_user
from seatrush.schemas.events import EventCreate, SectionPrice
from seatrush.schemas.venues import SectionCreate, VenueCreate
from seatrush.services.events import create_event
from seatrush.services.venues import create_venue

pytestmark = pytest.mark.anyio

PRICE = 150_000


@dataclass
class Show:
    event_id: uuid.UUID
    seats: list[uuid.UUID]  # A1 to A6


@pytest.fixture(autouse=True)
def use_test_session(db_session: AsyncSession) -> Iterator[None]:
    """Requests use the test's session, so everything they write is rolled back after."""

    async def override() -> AsyncIterator[AsyncSession]:
        yield db_session

    app.dependency_overrides[get_db] = override
    yield
    app.dependency_overrides.clear()


async def log_in(db: AsyncSession, name: str) -> None:
    """Requests from now on come from this new user."""
    user = User(username=name, email=f"{name}@example.com", password="not-a-real-hash")  # noqa: S106
    db.add(user)
    await db.flush()
    app.dependency_overrides[current_user] = lambda: user


async def make_show(db: AsyncSession, opens_in_days: int = -1, starts_in_days: int = 30) -> Show:
    section = SectionCreate(name="Balcony", rows=1, seats_per_row=6)
    venue = await create_venue(db, VenueCreate(name="Hall", city="Mumbai", sections=[section]))
    now = datetime.now(UTC)
    event = await create_event(
        db,
        EventCreate(
            title="Live",
            venue_id=venue.id,
            starts_at=now + timedelta(days=starts_in_days),
            sales_open_at=now + timedelta(days=opens_in_days),
            prices=[SectionPrice(section_id=venue.sections[0].id, price_paise=PRICE)],
        ),
    )
    seats = await db.scalars(
        select(Seat.id).where(Seat.section_id == venue.sections[0].id).order_by(Seat.number)
    )
    return Show(event.id, list(seats))


@pytest.fixture
async def show(db_session: AsyncSession) -> Show:
    """An event on sale with six free seats, and a logged-in fan."""
    await log_in(db_session, "asha")
    return await make_show(db_session)


async def order(event_id: uuid.UUID, seat_ids: list[uuid.UUID]) -> httpx2.Response:
    body = {"event_id": str(event_id), "seat_ids": [str(seat_id) for seat_id in seat_ids]}
    transport = httpx2.ASGITransport(app=app)
    async with httpx2.AsyncClient(transport=transport, base_url="http://test") as client:
        return await client.post("/orders", json=body)


def error_code(response: httpx2.Response) -> tuple[int, str]:
    return response.status_code, response.json()["error"]["code"]


async def sold_seats(db: AsyncSession, show: Show) -> set[uuid.UUID]:
    stmt = select(EventSeat.seat_id).where(
        EventSeat.event_id == show.event_id, EventSeat.status == SeatStatus.SOLD
    )
    return set(await db.scalars(stmt))


async def count(db: AsyncSession, model: type[Order] | type[Ticket]) -> int:
    return await db.scalar(select(func.count()).select_from(model)) or 0


async def test_order_sells_the_seats_and_creates_a_ticket_for_each(
    db_session: AsyncSession, show: Show
) -> None:
    response = await order(show.event_id, [show.seats[1], show.seats[0]])

    assert response.status_code == 201
    created = response.json()
    assert created["total_paise"] == 2 * PRICE
    assert [(t["row"], t["number"]) for t in created["tickets"]] == [("A", 1), ("A", 2)]
    assert await sold_seats(db_session, show) == set(show.seats[:2])
    assert (await count(db_session, Order), await count(db_session, Ticket)) == (1, 2)


async def test_one_sold_seat_refuses_the_whole_order(db_session: AsyncSession, show: Show) -> None:
    assert (await order(show.event_id, [show.seats[0]])).status_code == 201
    await log_in(db_session, "ravi")

    response = await order(show.event_id, [show.seats[1], show.seats[0]])

    assert error_code(response) == (409, "SEAT_UNAVAILABLE")
    assert await sold_seats(db_session, show) == {show.seats[0]}
    assert await count(db_session, Order) == 1


async def test_a_held_seat_cannot_be_bought(db_session: AsyncSession, show: Show) -> None:
    await db_session.execute(
        update(EventSeat).where(EventSeat.seat_id == show.seats[0]).values(status=SeatStatus.HELD)
    )

    assert error_code(await order(show.event_id, [show.seats[0]])) == (409, "SEAT_UNAVAILABLE")


async def test_a_seat_of_another_event_refuses_the_whole_order(
    db_session: AsyncSession, show: Show
) -> None:
    other = await make_show(db_session)

    response = await order(show.event_id, [show.seats[0], other.seats[0]])

    assert error_code(response) == (404, "SEAT_NOT_FOUND")
    assert await sold_seats(db_session, show) == set()


async def test_ticket_keeps_the_price_that_was_paid(db_session: AsyncSession, show: Show) -> None:
    await order(show.event_id, [show.seats[0]])
    await db_session.execute(update(EventSection).values(price_paise=PRICE * 2))
    await order(show.event_id, [show.seats[1]])

    prices = await db_session.scalars(select(Ticket.price_paise).order_by(Ticket.price_paise))
    assert list(prices) == [PRICE, PRICE * 2]


async def test_four_tickets_per_user_per_event(db_session: AsyncSession, show: Show) -> None:
    assert (await order(show.event_id, show.seats[:3])).status_code == 201

    assert error_code(await order(show.event_id, show.seats[3:5])) == (409, "TICKET_LIMIT_REACHED")

    assert (await order(show.event_id, show.seats[3:4])).status_code == 201
    await log_in(db_session, "ravi")
    assert (await order(show.event_id, show.seats[4:])).status_code == 201


@pytest.mark.usefixtures("show")
@pytest.mark.parametrize(
    ("opens_in_days", "starts_in_days"),
    [pytest.param(1, 30, id="not open yet"), pytest.param(-30, -1, id="already started")],
)
async def test_tickets_sell_only_between_opening_and_the_show(
    db_session: AsyncSession, opens_in_days: int, starts_in_days: int
) -> None:
    closed = await make_show(db_session, opens_in_days, starts_in_days)

    assert error_code(await order(closed.event_id, closed.seats[:1])) == (409, "SALES_CLOSED")


async def test_bad_requests_are_refused(show: Show) -> None:
    no_seats = await order(show.event_id, [])
    same_seat_twice = await order(show.event_id, [show.seats[0]] * 2)
    unknown_event = await order(uuid.uuid4(), [show.seats[0]])

    assert error_code(no_seats) == (422, "VALIDATION_ERROR")
    assert error_code(same_seat_twice) == (422, "VALIDATION_ERROR")
    assert error_code(unknown_event) == (404, "EVENT_NOT_FOUND")


async def test_order_needs_a_login(db_session: AsyncSession, show: Show) -> None:
    del app.dependency_overrides[current_user]

    assert (await order(show.event_id, [show.seats[0]])).status_code == 401
    assert await sold_seats(db_session, show) == set()
