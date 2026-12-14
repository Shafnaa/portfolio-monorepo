from typing import List, Union

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage

from app.dependencies import get_graph
from app.schemas.chat import ChatMessage, validate_history


def _messages(prompt: Union[str, List[ChatMessage]]) -> list[BaseMessage]:
    history = [ChatMessage(role="user", content=prompt)] if isinstance(prompt, str) else prompt
    validate_history(history)
    message_types = {"user": HumanMessage, "assistant": AIMessage, "system": SystemMessage}
    return [
        message_types[message.role](**message.model_dump(exclude={"role"}, exclude_none=True))
        for message in history
    ]


async def call_llm_api(prompt: Union[str, List[ChatMessage]], **kwargs) -> str:
    """
    Call the LangGraph agent non-streaming.
    """
    messages = _messages(prompt)
    state = await get_graph().ainvoke({"messages": messages})

    return state["final_answer"]

async def stream_llm_api(prompt: Union[str, List[ChatMessage]], **kwargs):
    """
    Stream only the saujana_node response token by token using LangGraph astream_events.
    """
    messages = _messages(prompt)

    graph = get_graph()

    streamed_any = False
    final_fallback_answer = None

    async for event in graph.astream_events({"messages": messages}, version="v2"):
        event_name = event.get("event")
        node_name = event.get("metadata", {}).get("langgraph_node")

        if event_name == "on_chat_model_stream" and node_name == "saujana":
            chunk = event["data"]["chunk"]
            if chunk.content:
                streamed_any = True
                yield chunk.content

        elif event_name == "on_chain_end" and node_name in ("gatekeeper", "saujana"):
            output = event.get("data", {}).get("output")
            if isinstance(output, dict) and output.get("final_answer"):
                final_fallback_answer = output["final_answer"]

    if not streamed_any and final_fallback_answer:
        yield final_fallback_answer
