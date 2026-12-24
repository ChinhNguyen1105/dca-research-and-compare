from typing import Any, Generic, TypeVar

from pydantic import BaseModel, ConfigDict, Field


T = TypeVar("T")


class PaginationMeta(BaseModel):
    """Metadata describing a paginated response."""

    model_config = ConfigDict(extra="forbid")

    page: int = Field(ge=1)
    page_size: int = Field(ge=1)
    total_items: int = Field(ge=0)
    total_pages: int = Field(ge=0)


class SuccessResponse(BaseModel, Generic[T]):
    """Standard successful API response."""

    success: bool = True
    message: str | None = None
    data: T
    pagination: PaginationMeta | None = None


class ErrorDetail(BaseModel):
    """A single validation or business error detail."""

    field: str | None = None
    message: str


class ErrorInfo(BaseModel):
    """Structured API error information."""

    code: str
    details: list[ErrorDetail] | list[dict[str, Any]] | None = None


class ErrorResponse(BaseModel):
    """Standard failed API response."""

    success: bool = False
    message: str
    error: ErrorInfo
