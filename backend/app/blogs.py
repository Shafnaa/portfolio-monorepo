from datetime import datetime
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.blog_service import BlogService
from app.notion_service import NotionService


router = APIRouter(tags=["blogs"])
_blog_service: BlogService | None = None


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


def get_blog_service() -> BlogService:
    global _blog_service
    if _blog_service is None:
        _blog_service = BlogService(NotionService.from_settings())
    return _blog_service


@router.get("/blogs", response_model=list[FeaturedPost])
def list_blogs() -> list[dict[str, Any]]:
    return get_blog_service().get_posts()


@router.get("/blogs/{post_id}", response_model=FeaturedPost)
def get_blog(post_id: str) -> dict[str, Any]:
    post = get_blog_service().get_post(post_id)
    if post is None:
        raise HTTPException(status_code=404, detail="Blog post not found")
    return post
