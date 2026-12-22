from datetime import datetime
from typing import Self
from uuid import UUID

from pydantic import BaseModel, Field, model_validator

MAX_TICKETS_PER_USER = 4  # per event (docs/PRODUCT.md)


class OrderCreate(BaseModel):
    event_id: UUID
    seat_ids: list[UUID] = Field(min_length=1, max_length=MAX_TICKETS_PER_USER)

    @model_validator(mode="after")
    def check_seats_are_different(self) -> Self:
        if len(set(self.seat_ids)) != len(self.seat_ids):
            raise ValueError("each seat can be ordered only once")
        return self


class TicketResponse(BaseModel):
    id: UUID
    seat_id: UUID
    row: str
    number: int
    price_paise: int


class OrderResponse(BaseModel):
    id: UUID
    event_id: UUID
    created_at: datetime
    total_paise: int
    tickets: list[TicketResponse]
