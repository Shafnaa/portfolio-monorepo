import unittest
from unittest.mock import Mock

from app.services.blogs import BlogService


class BlogServiceTests(unittest.TestCase):
    def test_get_posts_normalizes_and_caches_data_source_results(self):
        data_source = Mock()
        data_source.fetch_curated_posts.return_value = [
            {"id": "page-1", "title": "Post", "description": "Description", "url": "https://example.com", "thumbnail": None}
        ]
        service = BlogService(data_source, cache_ttl_seconds=300)

        self.assertEqual(service.get_posts(), service.get_posts())
        data_source.fetch_curated_posts.assert_called_once_with()

    def test_get_post_returns_matching_post(self):
        data_source = Mock()
        data_source.fetch_curated_posts.return_value = [
            {"id": "page-1", "title": "Post", "description": None, "url": "https://example.com", "thumbnail": None}
        ]
        service = BlogService(data_source)

        self.assertEqual(service.get_post("page-1")["title"], "Post")
        self.assertIsNone(service.get_post("missing"))


if __name__ == "__main__":
    unittest.main()
