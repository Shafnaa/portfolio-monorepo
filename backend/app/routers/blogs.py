from typing import Any

from fastapi import APIRouter, HTTPException
from app.dependencies import get_blog_service
from app.schemas.blogs import FeaturedPost


router = APIRouter(tags=["blogs"])


@router.get("/blogs", response_model=list[FeaturedPost])
def list_blogs() -> list[dict[str, Any]]:
    return get_blog_service().get_posts()


@router.get("/blogs/{post_id}", response_model=FeaturedPost)
def get_blog(post_id: str) -> dict[str, Any]:
    post = get_blog_service().get_post(post_id)
    if post is None:
        raise HTTPException(status_code=404, detail="Blog post not found")
    return post
