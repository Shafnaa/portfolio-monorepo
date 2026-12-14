from app.agents.portfolio import build_graph
from app.env import get_settings
from app.integrations.notion import NotionService
from app.services.blogs import BlogService


_blog_service: BlogService | None = None
_graph = None


def get_graph():
    global _graph
    if _graph is None:
        _graph = build_graph(get_settings().portfolio)
    return _graph


def get_blog_service() -> BlogService:
    global _blog_service
    if _blog_service is None:
        settings = get_settings().notion
        _blog_service = BlogService(NotionService(
            api_token=settings.notion_api_token,
            database_id=settings.notion_database_id,
        ))
    return _blog_service
