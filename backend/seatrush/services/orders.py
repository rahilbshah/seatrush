from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from seatrush.core.errors import AppError
from seatrush.models.event_seat import SeatStatus
from seatrush.models.order import Order
from seatrush.models.ticket import Ticket
from seatrush.repositories.events import get_with_venue
from seatrush.repositories.orders import (
    add_order,
    add_tickets,
    count_user_tickets,
    get_order_tickets,
    get_seats_for_sale,
    mark_sold,
)
from seatrush.schemas.orders import (
    MAX_TICKETS_PER_USER,
    OrderCreate,
    OrderResponse,
    TicketResponse,
)
from seatrush.services.events import EventNotFound


class SalesClosed(AppError):
    status_code = 409
    code = "SALES_CLOSED"


class TicketLimitReached(AppError):
    status_code = 409
    code = "TICKET_LIMIT_REACHED"


class SeatNotFound(AppError):
    status_code = 404
    code = "SEAT_NOT_FOUND"


class SeatUnavailable(AppError):
    status_code = 409
    code = "SEAT_UNAVAILABLE"


async def book_seats(
    db: AsyncSession, user_id: UUID, event_id: UUID, seat_ids: list[UUID]
) -> Order:
    """Sell the seats to the user and return the saved order. All seats or none.

    Check-then-write in separate steps, on purpose: two buyers at the same moment can both
    pass the check. Task 19 shows it, Phase 3 fixes it.

    Raises SeatNotFound if a seat isn't part of the event, and SeatUnavailable if any seat
    isn't available. Doesn't commit: create_order does.
    """
    # Check that the seats exist and are available.
    seats_for_sale = await get_seats_for_sale(db, event_id, seat_ids)
    if len(seats_for_sale) != len(seat_ids):
        raise SeatNotFound("One or more seats are not part of this event.")

    for seat in seats_for_sale:
        if seat.status != SeatStatus.AVAILABLE:
            raise SeatUnavailable("One or more seats are no longer available.")

    await mark_sold(db=db, event_seat_ids=[seat.event_seat_id for seat in seats_for_sale])

    order = Order(user_id=user_id, event_id=event_id)
    await add_order(db, order)

    tickets: list[Ticket] = []
    for seat in seats_for_sale:
        tickets.append(
            Ticket(
                order_id=order.id, event_seat_id=seat.event_seat_id, price_paise=seat.price_paise
            )
        )

    await add_tickets(db, tickets)
    return order


async def create_order(db: AsyncSession, user_id: UUID, data: OrderCreate) -> OrderResponse:
    """Check that the sale is open and the limit isn't reached, then book, in one transaction."""
    found = await get_with_venue(db, data.event_id)
    if found is None:
        raise EventNotFound(f"Event {data.event_id} does not exist.")
    event, _ = found
    if not event.sales_open_at <= datetime.now(UTC) < event.starts_at:
        raise SalesClosed("Tickets for this event are not on sale right now.")

    # Also check-then-write: two orders at once can pass the limit. Phase 3 fixes this too.
    owned = await count_user_tickets(db, user_id, data.event_id)
    if owned + len(data.seat_ids) > MAX_TICKETS_PER_USER:
        raise TicketLimitReached(f"You can buy at most {MAX_TICKETS_PER_USER} tickets per event.")

    order = await book_seats(db, user_id, data.event_id, data.seat_ids)
    tickets = await get_order_tickets(db, order.id)

    # The only commit: if anything above fails, no seat is sold and no order is saved.
    await db.commit()
    return OrderResponse(
        id=order.id,
        event_id=order.event_id,
        created_at=order.created_at,
        total_paise=sum(ticket.price_paise for ticket in tickets),
        tickets=[TicketResponse(**ticket._asdict()) for ticket in tickets],
    )
