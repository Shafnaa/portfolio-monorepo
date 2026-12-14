from collections.abc import Sequence
from typing import TypeVar

from app.schemas.pagination import PaginatedResponse, PaginationParams


T = TypeVar("T")


def build_page(items: Sequence[T], total: int, params: PaginationParams) -> PaginatedResponse[T]:
    """Wrap an already-paginated result using its full matching count."""
    total_pages = (total + params.items_per_page - 1) // params.items_per_page
    return PaginatedResponse[T](
        items=list(items),
        total=total,
        page=params.page,
        items_per_page=params.items_per_page,
        total_pages=total_pages,
        has_next=params.page < total_pages,
        has_previous=total > 0 and params.page > 1,
    )


def paginate_sequence(items: Sequence[T], params: PaginationParams) -> PaginatedResponse[T]:
    """Slice a complete, ordered collection without modifying it."""
    return build_page(
        items[params.offset:params.offset + params.items_per_page], len(items), params,
    )
