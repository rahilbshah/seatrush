from datetime import UTC, datetime
from typing import Annotated, Literal, Self
from uuid import UUID

from pydantic import AfterValidator, AwareDatetime, BaseModel, Field, model_validator

from seatrush.schemas.venues import Name

# ₹1,00,000. Catches typos, and stays far below what the integer column can hold.
MAX_PRICE_PAISE = 10_000_000

# A time without an offset is refused; everything else is stored and returned as UTC (global.md).
UtcDatetime = Annotated[AwareDatetime, AfterValidator(lambda value: value.astimezone(UTC))]


class SectionPrice(BaseModel):
    section_id: UUID
    price_paise: int = Field(ge=0, le=MAX_PRICE_PAISE)


class EventCreate(BaseModel):
    title: Name
    venue_id: UUID
    starts_at: UtcDatetime
    sales_open_at: UtcDatetime
    prices: list[SectionPrice] = Field(min_length=1, max_length=50)

    @model_validator(mode="after")
    def check_fields_together(self) -> Self:
        if self.sales_open_at >= self.starts_at:
            raise ValueError("sales must open before the event starts")
        if len({price.section_id for price in self.prices}) != len(self.prices):
            raise ValueError("each section can have only one price")
        return self


class EventResponse(BaseModel):
    id: UUID
    title: str
    venue_id: UUID
    starts_at: datetime
    sales_open_at: datetime
    created_at: datetime
    prices: list[SectionPrice]
    seat_count: int


class VenueSummary(BaseModel):
    id: UUID
    name: str
    city: str


class EventSummary(BaseModel):
    id: UUID
    title: str
    starts_at: datetime
    sales_open_at: datetime
    venue: VenueSummary


class EventList(BaseModel):
    items: list[EventSummary]
    page: int
    page_size: int
    total: int


class PricedSection(BaseModel):
    section_id: UUID
    name: str
    price_paise: int


class EventDetail(EventSummary):
    sections: list[PricedSection]


class SeatOnMap(BaseModel):
    seat_id: UUID
    row: str
    number: int
    status: Literal["available", "held", "sold"]


class SeatMap(BaseModel):
    event_id: UUID
    section_id: UUID
    seats: list[SeatOnMap]
