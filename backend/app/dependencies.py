from app.agents.portfolio import build_graph
from app.integrations.notion import NotionService
from app.services.blogs import BlogService


_blog_service: BlogService | None = None
_graph = None


def get_graph():
    global _graph
    if _graph is None:
        _graph = build_graph()
    return _graph


def get_blog_service() -> BlogService:
    global _blog_service
    if _blog_service is None:
        _blog_service = BlogService(NotionService.from_settings())
    return _blog_service
