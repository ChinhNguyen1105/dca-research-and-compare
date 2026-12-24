from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class PaginationParams(BaseModel):
    """Common query parameters for paginated API endpoints."""

    model_config = ConfigDict(extra="forbid")

    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=10, ge=1)
    keyword: str | None = None
    sort_by: str = "created_at"
    sort_order: Literal["asc", "desc"] = "desc"

    @property
    def offset(self) -> int:
        """Calculate the database offset."""
        return (self.page - 1) * self.page_size

    @property
    def limit(self) -> int:
        """Return the requested page size."""
        return self.page_size


def calculate_total_pages(
    total_items: int,
    page_size: int,
) -> int:
    """Calculate the total number of pages."""

    if total_items < 0:
        raise ValueError("total_items must not be negative.")

    if page_size <= 0:
        raise ValueError("page_size must be greater than zero.")

    if total_items == 0:
        return 0

    return (total_items + page_size - 1) // page_size
