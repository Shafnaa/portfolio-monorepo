import unittest
from unittest.mock import Mock, patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.routers.blogs import router


class BlogsRouterTests(unittest.TestCase):
    def test_get_blog_posts_returns_normalized_response(self):
        service = Mock()
        service.get_posts.return_value = [{"id": "1", "title": "Post", "description": None, "url": "https://example.com", "thumbnail": None, "platform": None, "featured": True, "sort_order": None, "published_at": None}]
        app = FastAPI()
        app.include_router(router, prefix="/api/v1")

        with patch("app.routers.blogs.get_blog_service", return_value=service):
            response = TestClient(app).get("/api/v1/blogs")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()[0]["title"], "Post")

    def test_get_missing_blog_returns_404(self):
        service = Mock()
        service.get_post.return_value = None
        app = FastAPI()
        app.include_router(router, prefix="/api/v1")

        with patch("app.routers.blogs.get_blog_service", return_value=service):
            response = TestClient(app).get("/api/v1/blogs/missing")

        self.assertEqual(response.status_code, 404)


if __name__ == "__main__":
    unittest.main()
