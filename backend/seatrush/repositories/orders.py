from typing import NamedTuple
from uuid import UUID

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from seatrush.models.event_seat import EventSeat, SeatStatus
from seatrush.models.event_section import EventSection
from seatrush.models.order import Order
from seatrush.models.seat import Seat
from seatrush.models.ticket import Ticket


class SeatForSale(NamedTuple):
    event_seat_id: UUID
    status: str
    price_paise: int


class SoldTicket(NamedTuple):
    id: UUID
    seat_id: UUID
    row: str
    number: int
    price_paise: int


async def get_seats_for_sale(
    db: AsyncSession, event_id: UUID, seat_ids: list[UUID]
) -> list[SeatForSale]:
    """The requested seats with their status and today's price.

    A seat that isn't part of the event is simply missing from the list.
    """
    stmt = (
        select(EventSeat.id, EventSeat.status, EventSection.price_paise)
        .join(Seat, Seat.id == EventSeat.seat_id)
        .join(
            EventSection,
            (EventSection.event_id == EventSeat.event_id)
            & (EventSection.section_id == Seat.section_id),
        )
        .where(EventSeat.event_id == event_id, EventSeat.seat_id.in_(seat_ids))
    )
    return [SeatForSale(*row) for row in await db.execute(stmt)]


async def mark_sold(db: AsyncSession, event_seat_ids: list[UUID]) -> None:
    """Set the seats to sold, whatever their status is now (naive on purpose, task 18b)."""
    stmt = update(EventSeat).where(EventSeat.id.in_(event_seat_ids)).values(status=SeatStatus.SOLD)
    await db.execute(stmt)


async def add_order(db: AsyncSession, order: Order) -> None:
    """Save the order without committing; Postgres fills in its id."""
    db.add(order)
    await db.flush()


async def add_tickets(db: AsyncSession, tickets: list[Ticket]) -> None:
    """Save the tickets without committing."""
    db.add_all(tickets)
    await db.flush()


async def count_user_tickets(db: AsyncSession, user_id: UUID, event_id: UUID) -> int:
    stmt = (
        select(func.count())
        .select_from(Ticket)
        .join(Order, Order.id == Ticket.order_id)
        .where(Order.user_id == user_id, Order.event_id == event_id)
    )
    return await db.scalar(stmt) or 0


async def get_order_tickets(db: AsyncSession, order_id: UUID) -> list[SoldTicket]:
    stmt = (
        select(Ticket.id, Seat.id, Seat.row, Seat.number, Ticket.price_paise)
        .join(EventSeat, EventSeat.id == Ticket.event_seat_id)
        .join(Seat, Seat.id == EventSeat.seat_id)
        .where(Ticket.order_id == order_id)
        .order_by(Seat.row, Seat.number)
    )
    return [SoldTicket(*row) for row in await db.execute(stmt)]
