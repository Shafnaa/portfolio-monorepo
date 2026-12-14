import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app.env import get_settings


TEST_ENV = {
    "NOTION_API_TOKEN": "test-token", "NOTION_DATABASE_ID": "test-db",
    "OPENAI_API_KEY": "test-key", "OPENAI_SMALL_MODEL": "small",
    "OPENAI_LARGE_MODEL": "large", "OPENAI_EMBEDDINGS_MODEL": "embeddings",
    "DB_NAME": "portfolio", "DB_USER": "user", "DB_PASSWORD": "p@ss/word",
}


class EnvironmentTests(unittest.TestCase):
    def setUp(self):
        get_settings.cache_clear()
        self.addCleanup(get_settings.cache_clear)
        self.enterContext(patch.dict(os.environ, TEST_ENV, clear=True))
        self.dotenv = self.enterContext(patch("app.env.load_dotenv"))

    def test_defaults_and_cached_settings(self):
        settings = get_settings()
        self.assertEqual(settings.portfolio.db_host, "localhost")
        self.assertEqual(settings.portfolio.db_port, 5432)
        self.assertIsNone(settings.portfolio.openai_base_url)
        self.assertIsNone(settings.portfolio.db_sslmode)
        self.assertEqual(settings.cors_allow_origins, ("http://localhost:5173",))
        self.assertEqual(settings.notion.notion_api_token, "test-token")
        self.assertIs(settings, get_settings())
        self.dotenv.assert_called_once()

    def test_missing_values_are_reported_without_secrets(self):
        os.environ["OPENAI_SMALL_MODEL"] = " "
        del os.environ["DB_NAME"]
        with self.assertRaises(RuntimeError) as error:
            get_settings()
        self.assertIn("OPENAI_SMALL_MODEL", str(error.exception))
        self.assertIn("DB_NAME", str(error.exception))
        self.assertNotIn("test-key", str(error.exception))

    def test_invalid_ports(self):
        for value in ("abc", "0", "65536"):
            with self.subTest(value=value):
                os.environ["DB_PORT"] = value
                with self.assertRaisesRegex(RuntimeError, "DB_PORT"):
                    get_settings()

    def test_optional_values_and_cors_parsing(self):
        os.environ.update({"DB_SSLMODE": "require", "DB_CHANNEL_BINDING": "prefer",
                           "OPENAI_BASE_URL": "https://example.com/v1",
                           "CORS_ALLOW_ORIGIN": " https://example.com ; ; http://localhost:3000 "})
        settings = get_settings()
        self.assertEqual(settings.portfolio.db_sslmode, "require")
        self.assertEqual(settings.portfolio.db_channel_binding, "prefer")
        self.assertEqual(settings.portfolio.openai_base_url, "https://example.com/v1")
        self.assertEqual(settings.cors_allow_origins, ("https://example.com", "http://localhost:3000"))

    def test_process_environment_overrides_dotenv(self):
        from dotenv import load_dotenv

        self.dotenv.side_effect = load_dotenv
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / ".env.local"
            path.write_text("DB_HOST=dotenv-host\nDB_USER=dotenv-user\n")
            with patch("app.env.BACKEND_DIR", Path(directory)):
                settings = get_settings()
        self.assertEqual(settings.portfolio.db_host, "dotenv-host")
        self.assertEqual(settings.portfolio.db_user, "user")

    def test_settings_repr_hides_secrets(self):
        representation = repr(get_settings())
        for secret in ("test-token", "test-key", "p@ss/word"):
            self.assertNotIn(secret, representation)
