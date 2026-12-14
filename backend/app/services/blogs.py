import time
from typing import Any

from app.schemas.blogs import FeaturedPost
from app.schemas.pagination import PaginatedResponse, PaginationParams
from app.utils.pagination import paginate_sequence


class BlogService:
    """Application service for cached, normalized featured posts."""

    def __init__(self, data_source: Any, cache_ttl_seconds: int = 600):
        self.data_source = data_source
        self.cache_ttl_seconds = cache_ttl_seconds
        self._cached_posts: list[dict[str, Any]] | None = None
        self._cache_expires_at = 0.0

    def get_posts(self) -> list[dict[str, Any]]:
        if self._cached_posts is None or time.monotonic() >= self._cache_expires_at:
            self._cached_posts = self.data_source.fetch_curated_posts()
            self._cache_expires_at = time.monotonic() + self.cache_ttl_seconds
        return self._cached_posts

    def get_post(self, post_id: str) -> dict[str, Any] | None:
        return next((post for post in self.get_posts() if post.get("id") == post_id), None)

    def list_posts(self, params: PaginationParams) -> PaginatedResponse[FeaturedPost]:
        posts = sorted(
            (FeaturedPost.model_validate(post) for post in self.get_posts()),
            key=lambda post: (
                post.sort_order is None,
                post.sort_order if post.sort_order is not None else 0,
                post.id or "",
            ),
        )
        return paginate_sequence(posts, params)
