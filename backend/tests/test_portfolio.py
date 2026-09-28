import unittest
from dataclasses import replace
from unittest.mock import AsyncMock, Mock, patch

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from sqlalchemy.engine import make_url

from app.agents.portfolio import build_graph
from app.env import PortfolioSettings


class PortfolioHistoryTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.small = Mock()
        self.large = Mock(ainvoke=AsyncMock(return_value=AIMessage(content="Answer")))
        self.enterContext(patch("app.agents.portfolio.ChatOpenAI", side_effect=[self.small, self.large]))
        self.enterContext(patch("app.agents.portfolio.OpenAIEmbeddings"))
        self.vector = self.enterContext(patch("app.agents.portfolio.PGVector")).return_value
        self.vector.similarity_search.return_value = [Mock(page_content="Project facts", metadata={})]
        self.settings = PortfolioSettings(
            openai_api_key="key", openai_small_model="small", openai_large_model="large",
            openai_embeddings_model="embed", db_name="db", db_user="user", db_password="pass",
        )
        self.history = [HumanMessage(content="What have you built?"),
                        AIMessage(content="An ultrasonic ruler."), HumanMessage(content="What did you learn?")]

    async def test_refined_question_replaces_last_turn_and_persona_is_system_only(self):
        self.small.with_structured_output.return_value.invoke.return_value = Mock(
            is_relevant=True, query="What did Saujana learn from the ultrasonic ruler?")
        result = await build_graph(self.settings).ainvoke({"messages": self.history})
        self.assertEqual(result["question"], "What did you learn?")
        gatekeeper_messages = self.small.with_structured_output.return_value.invoke.call_args.args[0]
        self.assertEqual(gatekeeper_messages[1:], self.history)
        sent = self.large.ainvoke.call_args.args[0]
        self.assertIsInstance(sent[0], SystemMessage)
        self.assertIn("Saujana Shafi", sent[0].content)
        self.assertIn("ultrasonic ruler", " ".join(sent[0].content.split()))
        self.assertEqual(sent[1:-1], self.history[:-1])
        self.assertEqual(sent[-1].content, result["query"])
        self.assertEqual(self.history[-1].content, "What did you learn?")
        self.assertEqual(len(sent), len(self.history) + 1)

    async def test_no_retrieval_needed_still_answers_with_history(self):
        self.small.with_structured_output.return_value.invoke.return_value = Mock(is_relevant=True, query=None)
        result = await build_graph(self.settings).ainvoke({"messages": self.history})
        self.assertEqual(result["final_answer"], "Answer")
        self.vector.similarity_search.assert_not_called()
        self.assertEqual(self.large.ainvoke.call_args.args[0][1:], self.history)

    async def test_empty_retrieval_retains_fallback(self):
        self.small.with_structured_output.return_value.invoke.return_value = Mock(is_relevant=True, query="project")
        self.vector.similarity_search.return_value = []
        result = await build_graph(self.settings).ainvoke({"messages": self.history})
        self.assertIn("couldn't find", result["final_answer"])
        self.large.ainvoke.assert_not_awaited()

    async def test_irrelevant_question_stops_before_generation(self):
        self.small.with_structured_output.return_value.invoke.return_value = Mock(is_relevant=False, query=None)
        result = await build_graph(self.settings).ainvoke({"messages": self.history})
        self.assertIn("not relevant", result["final_answer"])
        self.large.ainvoke.assert_not_awaited()

    async def test_refinement_preserves_images_and_message_metadata(self):
        self.small.with_structured_output.return_value.invoke.return_value = Mock(is_relevant=True, query="Refined")
        image = {"type": "image_url", "image_url": {"url": "https://example.com/image.png"}}
        original = HumanMessage(content=[{"type": "text", "text": "Question"}, image], name="visitor")
        await build_graph(self.settings).ainvoke({"messages": [original]})
        sent = self.large.ainvoke.call_args.args[0][-1]
        self.assertEqual(sent.content, [{"type": "text", "text": "Refined"}, image])
        self.assertEqual(sent.name, "visitor")
        self.assertEqual(original.content[0]["text"], "Question")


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
