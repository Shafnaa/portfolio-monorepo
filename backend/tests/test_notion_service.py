import unittest
from unittest.mock import patch

from app.integrations.notion import NotionService


class NotionServiceTests(unittest.TestCase):
    @patch("app.integrations.notion.Client")
    def test_fetch_curated_posts_maps_notion_properties(self, client_class):
        client = client_class.return_value
        client.databases.query.return_value = {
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
        client.databases.query.assert_called_once_with(database_id="database")

    @patch("app.integrations.notion.Client")
    def test_fetch_curated_posts_returns_empty_list_for_empty_database(self, client_class):
        client_class.return_value.databases.query.return_value = {"results": []}

        service = NotionService(api_token="token", database_id="database")

        self.assertEqual(service.fetch_curated_posts(), [])

    @patch("app.integrations.notion.Client")
    def test_fetch_curated_posts_skips_invalid_rows(self, client_class):
        client_class.return_value.databases.query.return_value = {
            "results": [{"properties": {"Title": {"title": "invalid"}}}]
        }

        service = NotionService(api_token="token", database_id="database")

        self.assertEqual(service.fetch_curated_posts(), [])


if __name__ == "__main__":
    unittest.main()
