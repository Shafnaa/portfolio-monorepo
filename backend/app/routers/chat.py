import json
import time
from typing import Union

from fastapi import APIRouter
from sse_starlette.sse import EventSourceResponse, ServerSentEvent

from app.schemas.chat import (
    ChatCompletionRequest,
    ChatCompletionResponse,
    ChatCompletionResponseChoice,
    ChatCompletionStreamResponse,
    ChatCompletionStreamResponseChoice,
    ChatMessage,
    DeltaMessage,
    Usage,
)
from app.services.chat import call_llm_api, stream_llm_api


router = APIRouter()


@router.post("/chat/completions", response_model=Union[ChatCompletionResponse, ChatCompletionStreamResponse])
async def create_chat_completion(request: ChatCompletionRequest):
    if request.stream:
        async def generate_stream():
            stream_id = f"chatcmpl-{int(time.time() * 1000)}"
            created = int(time.time())

            async for chunk in stream_llm_api(
                request.messages,
                **request.model_dump(exclude={"messages", "stream"})
            ):
                response = ChatCompletionStreamResponse(
                    id=stream_id,
                    created=created,
                    model=request.model,
                    choices=[
                        ChatCompletionStreamResponseChoice(
                            index=0,
                            delta=DeltaMessage(content=chunk),
                            finish_reason=None,
                        )
                    ],
                )

                yield ServerSentEvent(
                    data=response.model_dump_json()
                )

            # Final chunk
            final_response = {
                "id": stream_id,
                "object": "chat.completion.chunk",
                "created": created,
                "model": request.model,
                "choices": [
                    {
                        "index": 0,
                        "delta": {},
                        "finish_reason": "stop",
                    }
                ],
            }

            yield ServerSentEvent(
                data=json.dumps(final_response)
            )

            # OpenAI-compatible stream terminator
            yield ServerSentEvent(data="[DONE]")

        return EventSourceResponse(generate_stream())

    response_text = await call_llm_api(request.messages, **request.model_dump(exclude={'messages'}))

    return ChatCompletionResponse(
        id=f"chatcmpl-{int(time.time()*1000)}",
        created=int(time.time()),
        model=request.model,
        choices=[
            ChatCompletionResponseChoice(
                index=0,
                message=ChatMessage(role="assistant", content=response_text),
                finish_reason="stop"
            )
        ],
        usage=Usage(prompt_tokens=0, completion_tokens=0, total_tokens=0)  # Implement token counting as needed
    )
