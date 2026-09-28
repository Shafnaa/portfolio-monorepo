import unittest
from dataclasses import replace
from unittest.mock import patch

from sqlalchemy.engine import make_url

from app.agents.portfolio import build_graph
from app.env import PortfolioSettings


class PortfolioConfigurationTests(unittest.TestCase):
    @patch("app.agents.portfolio.ChatOpenAI")
    @patch("app.agents.portfolio.PGVector")
    @patch("app.agents.portfolio.OpenAIEmbeddings")
    def test_graph_uses_settings_and_encodes_database_credentials(self, embeddings, vector, llm):
        settings = PortfolioSettings(
            openai_api_key="key", openai_small_model="small", openai_large_model="large",
            openai_embeddings_model="embed", db_name="portfolio", db_user="user@host",
            db_password="p@ss/word", openai_base_url="https://example.com/v1",
        )
        for sslmode, channel_binding in [(None, None), ("require", "prefer")]:
            with self.subTest(sslmode=sslmode):
                graph = build_graph(replace(settings, db_sslmode=sslmode, db_channel_binding=channel_binding))
                self.assertIsNotNone(graph)
                url = make_url(vector.call_args.kwargs["connection"])
                self.assertEqual(url.password, settings.db_password)
                self.assertEqual(url.username, settings.db_user)
                self.assertEqual(dict(url.query), {} if sslmode is None else {
                    "sslmode": "require", "channel_binding": "prefer"})
                self.assertEqual(embeddings.call_args.kwargs["model"], "embed")
                self.assertEqual(llm.call_args.kwargs["model"], "large")
                self.assertEqual(llm.call_args.kwargs["base_url"], settings.openai_base_url)
