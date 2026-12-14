import json
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

from fastapi.testclient import TestClient
from langchain_core.messages import HumanMessage

with patch("app.env.get_settings", return_value=SimpleNamespace(
    cors_allow_origins=("https://test.example",),
)):
    from app.main import app


class ChatRouterTests(unittest.TestCase):
    def setUp(self):
        # Avoid external startup dependencies; exercise HTTP and graph orchestration.
        self.client = TestClient(app)
        self.payload = {
            "model": "test-model",
            "messages": [{"role": "user", "content": "Hello"}],
        }

    def test_health(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})

    def test_cors_uses_central_settings(self):
        response = self.client.options("/api/v1/chat/completions", headers={
            "Origin": "https://test.example", "Access-Control-Request-Method": "POST",
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["access-control-allow-origin"], "https://test.example")

    @patch("app.services.chat.get_graph")
    def test_chat_response(self, get_graph):
        get_graph.return_value.ainvoke = AsyncMock(return_value={"final_answer": "Hi"})
        response = self.client.post("/api/v1/chat/completions", json=self.payload)
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["object"], "chat.completion")
        self.assertEqual(body["model"], "test-model")
        self.assertEqual(body["choices"][0]["message"]["content"], "Hi")
        get_graph.return_value.ainvoke.assert_awaited_once_with({"messages": [HumanMessage(content="Hello")]})

    def test_invalid_history_returns_422_in_both_modes(self):
        for messages in ([], [{"role": "assistant", "content": "Hi"}],
                         [{"role": "user", "content": " "}],
                         [{"role": "user", "content": [{"type": "image_url", "image_url": {
                             "url": "https://example.com/image.png"}}]}],
                         [{"role": "tool", "content": "result"}, {"role": "user", "content": "Hi"}]):
            for stream in (False, True):
                with self.subTest(messages=messages, stream=stream):
                    response = self.client.post("/api/v1/chat/completions", json={
                        **self.payload, "messages": messages, "stream": stream,
                    })
                    self.assertEqual(response.status_code, 422)

    @patch("app.services.chat.get_graph")
    def test_stream_filters_other_nodes_and_finishes(self, get_graph):
        async def events(*args, **kwargs):
            for node, text in [("gatekeeper", "hidden"), ("saujana", "Hi")]:
                yield {"event": "on_chat_model_stream", "metadata": {"langgraph_node": node},
                       "data": {"chunk": SimpleNamespace(content=text)}}

        get_graph.return_value.astream_events = Mock(side_effect=events)
        response = self.client.post("/api/v1/chat/completions", json={**self.payload, "stream": True})
        self.assertEqual(response.status_code, 200)
        data = [line[6:] for line in response.text.splitlines() if line.startswith("data: ")]
        self.assertEqual(len(data), 3)
        self.assertEqual(json.loads(data[0])["choices"][0]["delta"]["content"], "Hi")
        self.assertEqual(json.loads(data[1])["choices"][0]["finish_reason"], "stop")
        self.assertEqual(data[2], "[DONE]")

    @patch("app.services.chat.get_graph")
    def test_stream_uses_final_answer_when_no_tokens(self, get_graph):
        async def events(*args, **kwargs):
            yield {"event": "on_chain_end", "metadata": {"langgraph_node": "gatekeeper"},
                   "data": {"output": {"final_answer": "Fallback"}}}

        get_graph.return_value.astream_events = Mock(side_effect=events)
        response = self.client.post("/api/v1/chat/completions", json={**self.payload, "stream": True})
        data = [line[6:] for line in response.text.splitlines() if line.startswith("data: ")]
        self.assertEqual(json.loads(data[0])["choices"][0]["delta"]["content"], "Fallback")
