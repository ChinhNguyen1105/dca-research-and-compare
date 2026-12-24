from collections.abc import Generator
from typing import Annotated

from fastapi import Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.shared.schemas.pagination import PaginationParams


def get_database() -> Generator[Session, None, None]:
    """Provide a database session for the current request."""
    yield from get_db()


def get_pagination_params(
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1)] = 10,
    keyword: Annotated[str | None, Query()] = None,
    sort_by: str = "created_at",
    sort_order: Annotated[str, Query(pattern="^(asc|desc)$")] = "desc",
) -> PaginationParams:
    """Parse and validate common pagination parameters."""
    return PaginationParams(
        page=page,
        page_size=page_size,
        keyword=keyword,
        sort_by=sort_by,
        sort_order=sort_order,
    )


DatabaseSession = Depends(get_database)
PaginationDependency = Depends(get_pagination_params)
