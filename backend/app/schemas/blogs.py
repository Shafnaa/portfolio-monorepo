from datetime import datetime

from pydantic import BaseModel


class FeaturedPost(BaseModel):
    id: str | None = None
    title: str
    description: str | None = None
    url: str
    thumbnail: str | None = None
    platform: str | None = None
    featured: bool = False
    sort_order: int | float | None = None
    published_at: datetime | str | None = None
