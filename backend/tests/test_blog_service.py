import unittest
from unittest.mock import Mock

from app.services.blogs import BlogService
from app.schemas.pagination import PaginationParams
from unittest.mock import patch


class BlogServiceTests(unittest.TestCase):
    def test_ordering_and_cache_are_shared_across_pages(self):
        source = Mock()
        source.fetch_curated_posts.return_value = [
            {"id": id, "title": id, "url": "https://example.com", "sort_order": order}
            for id, order in [("d", None), ("b", 1), ("c", 0), ("a", 1)]
        ]
        service = BlogService(source)
        first = service.list_posts(PaginationParams(items_per_page=2))
        second = service.list_posts(PaginationParams(page=2, items_per_page=2))
        self.assertEqual([post.id for post in first.items], ["c", "a"])
        self.assertEqual([post.id for post in second.items], ["b", "d"])
        self.assertEqual(first.total, 4)
        source.fetch_curated_posts.assert_called_once()

    def test_failed_refresh_does_not_cache_partial_results(self):
        source = Mock()
        source.fetch_curated_posts.side_effect = [[], RuntimeError("second page failed"), []]
        service = BlogService(source, cache_ttl_seconds=10)
        with patch("app.services.blogs.time.monotonic", return_value=0):
            self.assertEqual(service.list_posts(PaginationParams()).total, 0)
        with patch("app.services.blogs.time.monotonic", return_value=11):
            with self.assertRaises(RuntimeError):
                service.list_posts(PaginationParams())
            self.assertEqual(service.list_posts(PaginationParams()).total, 0)
        self.assertEqual(source.fetch_curated_posts.call_count, 3)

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
