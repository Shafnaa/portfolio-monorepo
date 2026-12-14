import unittest
from unittest.mock import AsyncMock, Mock, patch

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from app.schemas.chat import ChatMessage
from app.services.chat import call_llm_api, stream_llm_api


class ChatHistoryServiceTests(unittest.IsolatedAsyncioTestCase):
    @patch("app.services.chat.get_graph")
    async def test_both_paths_preserve_full_multimodal_history(self, get_graph):
        history = [ChatMessage(role="system", content="Be concise"),
                   ChatMessage(role="user", content="Projects?", name="visitor"),
                   ChatMessage(role="assistant", content="A ruler"),
                   ChatMessage(role="user", content=[{"type": "text", "text": "This?"},
                       {"type": "image_url", "image_url": {"url": "https://example.com/image.png"}}])]
        graph = get_graph.return_value
        graph.ainvoke = AsyncMock(return_value={"final_answer": "Yes"})

        async def events(*args, **kwargs):
            yield {"event": "on_chain_end", "metadata": {"langgraph_node": "saujana"},
                   "data": {"output": {"final_answer": "Yes"}}}

        graph.astream_events = Mock(side_effect=events)
        self.assertEqual(await call_llm_api(history), "Yes")
        self.assertEqual([text async for text in stream_llm_api(history)], ["Yes"])
        normal = graph.ainvoke.call_args.args[0]
        streamed = graph.astream_events.call_args.args[0]
        self.assertEqual(normal, streamed)
        messages = normal["messages"]
        self.assertEqual([type(m) for m in messages], [SystemMessage, HumanMessage, AIMessage, HumanMessage])
        self.assertEqual(messages[1].name, "visitor")
        self.assertEqual(messages[-1].content[1]["image_url"]["url"], "https://example.com/image.png")

    @patch("app.services.chat.get_graph")
    async def test_plain_string_becomes_single_user_turn(self, get_graph):
        get_graph.return_value.ainvoke = AsyncMock(return_value={"final_answer": "Hi"})
        await call_llm_api("Hello")
        get_graph.return_value.ainvoke.assert_awaited_once_with({"messages": [HumanMessage(content="Hello")]})
