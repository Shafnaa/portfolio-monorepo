from typing import List, Union

from app.dependencies import get_graph
from app.schemas.chat import ChatMessage


async def call_llm_api(prompt: Union[str, List[ChatMessage]], **kwargs) -> str:
    """
    Call the LangGraph agent non-streaming.
    """
    last_msg = prompt if isinstance(prompt, str) else prompt[-1].content
    if isinstance(last_msg, list):
        question = "".join(part.text for part in last_msg if getattr(part, "type", "") == "text")
    else:
        question = last_msg

    state = await get_graph().ainvoke({"question": question})

    return state["final_answer"]

async def stream_llm_api(prompt: Union[str, List[ChatMessage]], **kwargs):
    """
    Stream only the saujana_node response token by token using LangGraph astream_events.
    """
    last_msg = prompt if isinstance(prompt, str) else prompt[-1].content
    if isinstance(last_msg, list):
        question = "".join(part.text for part in last_msg if getattr(part, "type", "") == "text")
    else:
        question = last_msg

    graph = get_graph()

    streamed_any = False
    final_fallback_answer = None

    async for event in graph.astream_events({"question": question}, version="v2"):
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
