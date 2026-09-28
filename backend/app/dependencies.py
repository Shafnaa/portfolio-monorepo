from app.integrations.notion import NotionService
from app.services.blogs import BlogService


_blog_service: BlogService | None = None


def get_blog_service() -> BlogService:
    global _blog_service
    if _blog_service is None:
        _blog_service = BlogService(NotionService.from_settings())
    return _blog_service
