import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, func, text
from sqlalchemy.orm import Mapped, mapped_column

from seatrush.core.database import Base


class Ticket(Base):
    """One sold seat.

    event_seat_id is deliberately NOT unique yet: task 19 has to show the overselling first.
    Phase 3 adds the protection. Until then, booking is not safe for real users.
    """

    __tablename__ = "tickets"
    __table_args__ = (CheckConstraint("price_paise >= 0", name="ck_tickets_price_non_negative"),)

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True, server_default=text("gen_random_uuid()")
    )

    # No ondelete: a paid ticket must never disappear with something else.
    order_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("orders.id"), index=True)
    event_seat_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("event_seats.id"), index=True)

    # The price that was paid. The event's price can change later.
    price_paise: Mapped[int] = mapped_column(Integer)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
