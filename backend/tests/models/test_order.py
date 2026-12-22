"""The rules the database itself must enforce for orders and tickets (task 18a)."""

import uuid
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import delete
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from seatrush.models.event import Event
from seatrush.models.event_seat import EventSeat
from seatrush.models.order import Order
from seatrush.models.seat import Seat
from seatrush.models.section import Section
from seatrush.models.ticket import Ticket
from seatrush.models.user import User
from seatrush.models.venue import Venue

pytestmark = pytest.mark.anyio

SHOW = datetime(2027, 3, 5, 14, 30, tzinfo=UTC)


@pytest.fixture
async def ticket(db_session: AsyncSession) -> Ticket:
    """One paid ticket: a fan's order for the only seat of an event."""
    venue = Venue(name="Town Hall", city="Mumbai")
    fan = User(username="fan", email="fan@example.com", password="not-a-real-hash")  # noqa: S106
    db_session.add_all([venue, fan])
    await db_session.flush()
    section = Section(name="Balcony", venue_id=venue.id)
    event = Event(
        title="Live", venue_id=venue.id, starts_at=SHOW, sales_open_at=SHOW - timedelta(days=30)
    )
    db_session.add_all([section, event])
    await db_session.flush()
    seat = Seat(section_id=section.id, row="A", number=1)
    order = Order(user_id=fan.id, event_id=event.id)
    db_session.add_all([seat, order])
    await db_session.flush()
    event_seat = EventSeat(event_id=event.id, seat_id=seat.id)
    db_session.add(event_seat)
    await db_session.flush()
    ticket = Ticket(order_id=order.id, event_seat_id=event_seat.id, price_paise=150_000)
    db_session.add(ticket)
    await db_session.flush()
    return ticket


async def test_negative_ticket_price_is_refused(db_session: AsyncSession, ticket: Ticket) -> None:
    ticket.price_paise = -1
    with pytest.raises(IntegrityError, match="ck_tickets_price_non_negative"):
        await db_session.flush()


async def test_ticket_needs_a_real_order(db_session: AsyncSession, ticket: Ticket) -> None:
    db_session.add(
        Ticket(order_id=uuid.uuid4(), event_seat_id=ticket.event_seat_id, price_paise=100)
    )
    with pytest.raises(IntegrityError, match="tickets_order_id_fkey"):
        await db_session.flush()


@pytest.mark.usefixtures("ticket")
@pytest.mark.parametrize(
    ("model", "refused_by"),
    [
        pytest.param(User, "orders_user_id_fkey", id="user"),
        pytest.param(Event, "orders_event_id_fkey", id="event"),
        pytest.param(EventSeat, "tickets_event_seat_id_fkey", id="event seat"),
        pytest.param(Order, "tickets_order_id_fkey", id="order"),
    ],
)
async def test_nothing_a_paid_ticket_depends_on_can_be_deleted(
    db_session: AsyncSession, model: type[User | Event | EventSeat | Order], refused_by: str
) -> None:
    with pytest.raises(IntegrityError, match=refused_by):
        await db_session.execute(delete(model))
