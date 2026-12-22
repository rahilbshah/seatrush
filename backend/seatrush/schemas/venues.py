from datetime import datetime
from typing import Annotated, Self
from uuid import UUID

from pydantic import BaseModel, Field, StringConstraints, model_validator

# The stadium in docs/PRODUCT.md. Without a cap, one request could fill the database.
MAX_SEATS_PER_VENUE = 50_000

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]


class SectionCreate(BaseModel):
    name: Name
    rows: int = Field(ge=1, le=26)  # row labels are the letters A to Z
    seats_per_row: int = Field(ge=1, le=100)


class VenueCreate(BaseModel):
    name: Name
    city: Name
    sections: list[SectionCreate] = Field(min_length=1, max_length=50)

    @model_validator(mode="after")
    def check_sections_together(self) -> Self:
        names = [section.name for section in self.sections]
        if len(set(names)) != len(names):
            raise ValueError("section names must be unique within a venue")
        if sum(s.rows * s.seats_per_row for s in self.sections) > MAX_SEATS_PER_VENUE:
            raise ValueError(f"a venue can have at most {MAX_SEATS_PER_VENUE} seats")
        return self


class SectionResponse(BaseModel):
    id: UUID
    name: str
    seat_count: int


class VenueResponse(BaseModel):
    id: UUID
    name: str
    city: str
    created_at: datetime
    sections: list[SectionResponse]
