from pydantic import BaseModel, Field


class PageParams(BaseModel):
    """`?page=2&page_size=20`. Offset pagination for now; cursors come in Phase 2 (roadmap)."""

    # Capped so the offset can't overflow Postgres' bigint.
    page: int = Field(default=1, ge=1, le=1_000_000)
    page_size: int = Field(default=20, ge=1, le=100)

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.page_size
