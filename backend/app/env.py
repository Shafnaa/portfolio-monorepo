"""Typed process configuration, loaded once from environment and backend dotenv."""

import os
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv


BACKEND_DIR = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class NotionSettings:
    notion_api_token: str = field(repr=False)
    notion_database_id: str


@dataclass(frozen=True)
class PortfolioSettings:
    openai_api_key: str = field(repr=False)
    openai_small_model: str
    openai_large_model: str
    openai_embeddings_model: str
    db_name: str
    db_user: str
    db_password: str = field(repr=False)
    openai_base_url: str | None = None
    db_host: str = "localhost"
    db_port: int = 5432
    db_sslmode: str | None = None
    db_channel_binding: str | None = None


@dataclass(frozen=True)
class Settings:
    notion: NotionSettings
    portfolio: PortfolioSettings
    cors_allow_origins: tuple[str, ...]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Process environment takes precedence over backend/.env.local and defaults."""
    load_dotenv(BACKEND_DIR / ".env.local", override=False)

    required = (
        "NOTION_API_TOKEN", "NOTION_DATABASE_ID", "OPENAI_API_KEY",
        "OPENAI_SMALL_MODEL", "OPENAI_LARGE_MODEL", "OPENAI_EMBEDDINGS_MODEL",
        "DB_NAME", "DB_USER", "DB_PASSWORD",
    )
    missing = [name for name in required if not os.getenv(name, "").strip()]
    if missing:
        raise RuntimeError("Missing required environment variable(s): " + ", ".join(missing))

    try:
        port = int(os.getenv("DB_PORT", "5432"))
        if not 1 <= port <= 65535:
            raise ValueError
    except ValueError:
        raise RuntimeError("DB_PORT must be an integer between 1 and 65535") from None

    return Settings(
        notion=NotionSettings(
            notion_api_token=os.environ["NOTION_API_TOKEN"].strip(),
            notion_database_id=os.environ["NOTION_DATABASE_ID"].strip(),
        ),
        portfolio=PortfolioSettings(
            openai_api_key=os.environ["OPENAI_API_KEY"].strip(),
            openai_small_model=os.environ["OPENAI_SMALL_MODEL"].strip(),
            openai_large_model=os.environ["OPENAI_LARGE_MODEL"].strip(),
            openai_embeddings_model=os.environ["OPENAI_EMBEDDINGS_MODEL"].strip(),
            openai_base_url=os.getenv("OPENAI_BASE_URL", "").strip() or None,
            db_host=os.getenv("DB_HOST", "localhost").strip() or "localhost",
            db_port=port,
            db_name=os.environ["DB_NAME"].strip(),
            db_user=os.environ["DB_USER"].strip(),
            db_password=os.environ["DB_PASSWORD"],
            db_sslmode=os.getenv("DB_SSLMODE", "").strip() or None,
            db_channel_binding=os.getenv("DB_CHANNEL_BINDING", "").strip() or None,
        ),
        cors_allow_origins=tuple(
            origin.strip()
            for origin in os.getenv("CORS_ALLOW_ORIGIN", "http://localhost:5173").split(";")
            if origin.strip()
        ),
    )
