import unittest
from unittest.mock import Mock, patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.routers.blogs import router
from app.services.blogs import BlogService


class BlogsRouterTests(unittest.TestCase):
    def test_get_blog_posts_returns_normalized_response(self):
        source = Mock()
        source.fetch_curated_posts.return_value = [{"id": "1", "title": "Post", "description": None, "url": "https://example.com", "thumbnail": None, "platform": None, "featured": True, "sort_order": None, "published_at": None}]
        service = BlogService(source)
        app = FastAPI()
        app.include_router(router, prefix="/api/v1")

        with patch("app.routers.blogs.get_blog_service", return_value=service):
            response = TestClient(app).get("/api/v1/blogs")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["items"][0]["title"], "Post")
        self.assertEqual(response.json()["total"], 1)
        self.assertEqual(response.json()["items_per_page"], 10)

    def test_page_parameters_and_validation(self):
        source = Mock()
        source.fetch_curated_posts.return_value = [
            {"id": str(i), "title": str(i), "url": "https://example.com", "sort_order": i}
            for i in range(12)
        ]
        app = FastAPI()
        app.include_router(router, prefix="/api/v1")
        client = TestClient(app)
        with patch("app.routers.blogs.get_blog_service", return_value=BlogService(source)):
            response = client.get("/api/v1/blogs?page=2&items_per_page=5")
            self.assertEqual(response.status_code, 200)
            self.assertEqual([item["id"] for item in response.json()["items"]], ["5", "6", "7", "8", "9"])
            self.assertEqual(response.json()["total_pages"], 3)
            self.assertEqual(client.get("/api/v1/blogs/11").json()["id"], "11")
            self.assertEqual(client.get("/api/v1/blogs?page=99").json()["items"], [])
            for query in ("page=0", "page=abc", "items_per_page=0", "items_per_page=101"):
                self.assertEqual(client.get(f"/api/v1/blogs?{query}").status_code, 422)
        source.fetch_curated_posts.assert_called_once()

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
