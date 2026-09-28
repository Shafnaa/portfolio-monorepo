from typing import Annotated, Any

from fastapi import APIRouter, HTTPException, Query
from app.dependencies import get_blog_service
from app.schemas.blogs import FeaturedPost
from app.schemas.pagination import PaginatedResponse, PaginationParams


router = APIRouter(tags=["blogs"])


@router.get("/blogs", response_model=PaginatedResponse[FeaturedPost])
def list_blogs(params: Annotated[PaginationParams, Query()]) -> PaginatedResponse[FeaturedPost]:
    return get_blog_service().list_posts(params)


@router.get("/blogs/{post_id}", response_model=FeaturedPost)
def get_blog(post_id: str) -> dict[str, Any]:
    post = get_blog_service().get_post(post_id)
    if post is None:
        raise HTTPException(status_code=404, detail="Blog post not found")
    return post
