import unittest
from unittest.mock import patch

import httpx
from notion_client import Client

from app.integrations.notion import NotionService


class NotionServiceTests(unittest.TestCase):
    @patch("app.integrations.notion.Client")
    def test_fetch_curated_posts_maps_notion_properties(self, client_class):
        client = client_class.return_value
        client.databases.retrieve.return_value = {"data_sources": [{"id": "source"}]}
        client.data_sources.query.return_value = {
            "results": [
                {
                    "properties": {
                        "Title": {"title": [{"plain_text": "My post"}]},
                        "Description": {"rich_text": [{"plain_text": "A description"}]},
                        "URL": {"url": "https://example.com/post"},
                        "Thumbnail": {"url": "https://example.com/image.jpg"},
                    }
                }
            ]
        }

        service = NotionService(api_token="token", database_id="database")

        self.assertEqual(
            service.fetch_curated_posts(),
            [{
                "id": None,
                "title": "My post",
                "description": "A description",
                "url": "https://example.com/post",
                "thumbnail": "https://example.com/image.jpg",
                "platform": None,
                "featured": False,
                "sort_order": None,
                "published_at": None,
            }],
        )
        client.databases.retrieve.assert_called_once_with(database_id="database")
        client.data_sources.query.assert_called_once_with(data_source_id="source")

    @patch("app.integrations.notion.Client")
    def test_fetch_curated_posts_returns_empty_list_for_empty_database(self, client_class):
        client_class.return_value.databases.retrieve.return_value = {"data_sources": [{"id": "source"}]}
        client_class.return_value.data_sources.query.return_value = {"results": []}

        service = NotionService(api_token="token", database_id="database")

        self.assertEqual(service.fetch_curated_posts(), [])

    @patch("app.integrations.notion.Client")
    def test_fetch_curated_posts_skips_invalid_rows(self, client_class):
        client_class.return_value.databases.retrieve.return_value = {"data_sources": [{"id": "source"}]}
        client_class.return_value.data_sources.query.return_value = {
            "results": [{"properties": {"Title": {"title": "invalid"}}}]
        }

        service = NotionService(api_token="token", database_id="database")

        self.assertEqual(service.fetch_curated_posts(), [])


class NotionSDKTests(unittest.TestCase):
    def service(self, handler):
        client = Client(auth="test-token", client=httpx.Client(transport=httpx.MockTransport(handler)))
        self.addCleanup(client.close)
        with patch("app.integrations.notion.Client", return_value=client):
            return NotionService(api_token="test-token", database_id="database")

    def test_actual_sdk_resolves_database_before_querying_data_source(self):
        requests = []

        def handler(request):
            requests.append((request.method, request.url.path))
            if request.url.path == "/v1/databases/database":
                return httpx.Response(200, json={"data_sources": [{"id": "source"}]})
            return httpx.Response(200, json={"results": []})

        self.assertEqual(self.service(handler).fetch_curated_posts(), [])
        self.assertEqual(requests, [("GET", "/v1/databases/database"),
                                    ("POST", "/v1/data_sources/source/query")])

    def test_not_found_error_explains_database_access(self):
        service = self.service(lambda request: httpx.Response(404, json={
            "object": "error", "status": 404, "code": "object_not_found", "message": "Not found",
        }))
        with self.assertRaisesRegex(RuntimeError, "NOTION_DATABASE_ID.*connection"):
            service.fetch_curated_posts()

    def test_ambiguous_data_sources_are_reported(self):
        service = self.service(lambda request: httpx.Response(200, json={
            "data_sources": [{"id": "a"}, {"id": "b"}],
        }))
        with self.assertRaisesRegex(RuntimeError, "multiple data sources"):
            service.fetch_curated_posts()


if __name__ == "__main__":
    unittest.main()
