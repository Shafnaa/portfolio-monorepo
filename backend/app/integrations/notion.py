import logging
from typing import Any

from notion_client import Client
from notion_client.errors import APIResponseError

logger = logging.getLogger(__name__)


class NotionService:
    """Read and normalize curated posts from a Notion database."""

    def __init__(self, api_token: str, database_id: str):
        self.database_id = database_id
        self.client = Client(auth=api_token)

    def fetch_curated_posts(self) -> list[dict[str, str | None]]:
        try:
            database = self.client.databases.retrieve(database_id=self.database_id)
            sources = database.get("data_sources", [])
            if not sources:
                raise RuntimeError(f"Notion database '{self.database_id}' has no accessible data source")
            if len(sources) > 1:
                raise RuntimeError(
                    f"Notion database '{self.database_id}' has multiple data sources; "
                    "the curated-post integration requires a single-source database"
                )
            pages = []
            query = {"data_source_id": sources[0]["id"]}
            while True:
                response = self.client.data_sources.query(**query)
                pages.extend(response.get("results", []))
                if not response.get("has_more", False):
                    break
                cursor = response.get("next_cursor")
                if not cursor or cursor == query.get("start_cursor"):
                    raise RuntimeError("Notion returned an invalid pagination cursor")
                query["start_cursor"] = cursor
        except APIResponseError as exc:
            if exc.code == "object_not_found":
                raise RuntimeError(
                    "Notion database or data source not found. Check NOTION_DATABASE_ID "
                    "and share the database with the integration's connection."
                ) from exc
            raise RuntimeError(
                f"Unable to query Notion database '{self.database_id}': {exc.code.value}"
            ) from exc

        posts = []
        for page in pages:
            try:
                post = self._map_page(page)
            except (AttributeError, TypeError, ValueError) as exc:
                logger.warning("Skipping invalid Notion post: %s", exc)
                continue
            if post is not None:
                posts.append(post)
        return posts

    @staticmethod
    def _map_page(page: dict[str, Any]) -> dict[str, str | None] | None:
        properties = page["properties"]
        title = NotionService._text_value(properties, "Title", "title")
        description = NotionService._text_value(properties, "Description", "rich_text")
        url = NotionService._url_value(properties, "URL")
        thumbnail = NotionService._file_url_value(properties, "Thumbnail")

        if not title or not url:
            raise ValueError("post requires a title and URL")
        return {
            "id": page.get("id"),
            "title": title,
            "description": description,
            "url": url,
            "thumbnail": thumbnail,
            "platform": NotionService._select_value(properties, "Platform"),
            "featured": NotionService._checkbox_value(properties, "Featured"),
            "sort_order": NotionService._number_value(properties, "Sort Order"),
            "published_at": page.get("created_time"),
        }

    @staticmethod
    def _text_value(properties: dict[str, Any], name: str, kind: str) -> str | None:
        values = properties.get(name, {}).get(kind, [])
        if not isinstance(values, list):
            raise ValueError(f"{name} must be a list of rich text values")
        return "".join(item.get("plain_text", "") for item in values).strip() or None

    @staticmethod
    def _url_value(properties: dict[str, Any], name: str) -> str | None:
        value = properties.get(name, {}).get("url")
        if value is not None and not isinstance(value, str):
            raise ValueError(f"{name} must be a URL string")
        return value

    @staticmethod
    def _file_url_value(properties: dict[str, Any], name: str) -> str | None:
        files = properties.get(name, {}).get("files", [])
        if not isinstance(files, list):
            raise ValueError(f"{name} must be a list of files")
        if not files:
            return None

        file = files[0]
        file_type = file.get("type")
        if file_type not in ("file", "external"):
            return None
        value = file.get(file_type, {}).get("url")
        if value is not None and not isinstance(value, str):
            raise ValueError(f"{name} file URL must be a string")
        return value

    @staticmethod
    def _select_value(properties: dict[str, Any], name: str) -> str | None:
        value = properties.get(name, {}).get("select")
        return value.get("name") if isinstance(value, dict) else None

    @staticmethod
    def _checkbox_value(properties: dict[str, Any], name: str) -> bool:
        return bool(properties.get(name, {}).get("checkbox", False))

    @staticmethod
    def _number_value(properties: dict[str, Any], name: str) -> int | float | None:
        value = properties.get(name, {}).get("number")
        if value is not None and not isinstance(value, (int, float)):
            raise ValueError(f"{name} must be a number")
        return value
