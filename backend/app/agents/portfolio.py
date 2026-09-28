from typing import Optional, TypedDict

from langchain_core.messages import BaseMessage, SystemMessage, HumanMessage
from langchain_openai import ChatOpenAI
from langchain_openai import OpenAIEmbeddings
from langchain_postgres import PGVector
from langgraph.graph import StateGraph, END
from pydantic import BaseModel, Field
from sqlalchemy import URL

from app.env import PortfolioSettings


class Gatekeeper(BaseModel):
    is_relevant: bool = Field(
        description="Indicates whether the input question is relevant about getting to know the person, their experience, and their projects."
    )
    query: Optional[str] = Field(
        description="If relevant, a refined version of the question focused on the person's experience and projects."
    )


class PortfolioState(TypedDict):
    messages: list[BaseMessage]
    question: str
    is_relevant: bool
    query: Optional[str]
    retrieved_context: Optional[list[dict]]
    final_answer: str


def build_graph(settings: PortfolioSettings):
    embeddings = OpenAIEmbeddings(
        model=settings.openai_embeddings_model,
        base_url=settings.openai_base_url,
        api_key=settings.openai_api_key,
        check_embedding_ctx_length=False,
    )

    connection = URL.create(
        "postgresql+psycopg",
        username=settings.db_user,
        password=settings.db_password,
        host=settings.db_host,
        port=settings.db_port,
        database=settings.db_name,
        query={
            key: value for key, value in {
                "sslmode": settings.db_sslmode,
                "channel_binding": settings.db_channel_binding,
            }.items() if value is not None
        },
    ).render_as_string(hide_password=False)
    vector_store = PGVector(
        embeddings=embeddings,
        collection_name="my_docs",
        connection=connection,
        use_jsonb=True,
    )

    small_llm = ChatOpenAI(
        model=settings.openai_small_model,
        api_key=settings.openai_api_key,
        base_url=settings.openai_base_url,
        temperature=0.5,
    )

    large_llm = ChatOpenAI(
        model=settings.openai_large_model,
        api_key=settings.openai_api_key,
        base_url=settings.openai_base_url,
        temperature=0.5,
    )

    gatekeeper = small_llm.with_structured_output(Gatekeeper)

    def gatekeeper_node(state: PortfolioState):
        messages = state["messages"]
        if not messages or not isinstance(messages[-1], HumanMessage):
            raise ValueError("Chat history must end with a user message")
        content = messages[-1].content
        question = content if isinstance(content, str) else "".join(
            part if isinstance(part, str) else part.get("text", "")
            for part in content if isinstance(part, str) or part.get("type") == "text"
        )
        if not question.strip():
            raise ValueError("The last user message must contain text")
        state["question"] = question
        result = gatekeeper.invoke(
            [
                SystemMessage(
                    content="You are a gatekeeper for Saujana Shafi's personal portfolio assistant. Classify only the final user message, using earlier conversation to resolve references and follow-up questions. If unrelated to Saujana or the portfolio, return is_relevant=False and query=None. For questions requiring retrieval about experience, projects, or skills, return is_relevant=True and a standalone refined query preserving the user's intent. For relevant conversation that needs no retrieval, return is_relevant=True and query=None."
                ),
                *messages,
            ]
        )

        if not result.is_relevant:
            state["is_relevant"] = False
            state["final_answer"] = (
                "I'm sorry, but your question is not relevant to getting to know me and my portfolio. "
                "Please ask a question that is related to my experience, projects, or skills."
            )
        else:
            state["is_relevant"] = True
            state["query"] = result.query.strip() or None if result.query else None

        return state

    def retrieval_node(state: PortfolioState):
        results = vector_store.similarity_search(state["query"], k=3)
        state["retrieved_context"] = [
            {
                "page_content": doc.page_content,
                "metadata": doc.metadata,
            }
            for doc in results
        ]
        return state

    async def saujana_node(state: PortfolioState):
        if state.get("query") and not state.get("retrieved_context"):
            state["final_answer"] = (
                "I'm sorry, but I couldn't find any relevant information in my portfolio to answer your question. "
                "Please ask a different question that is related to my experience, projects, or skills."
            )
            return state
        
        context = "\n\n".join(
            [
                f"{doc['page_content']} [metadata: {doc['metadata']}]"
                for doc in state.get("retrieved_context", [])
            ]
        )

        history = state["messages"]
        last_message = history[-1]
        updated_question = state.get("query") or state["question"]
        content = last_message.content
        if isinstance(content, list):
            # Replace text once while keeping image blocks and message metadata.
            updated_content = []
            replaced = False
            for part in content:
                if isinstance(part, str) or part.get("type") == "text":
                    if not replaced:
                        updated_content.append({"type": "text", "text": updated_question})
                        replaced = True
                else:
                    updated_content.append(part)
        else:
            updated_content = updated_question
        updated_message = last_message.model_copy(update={"content": updated_content}, deep=True)

        final_answer = await large_llm.ainvoke(
            [
                SystemMessage(
                    content=f"""
You are a personal portfolio assistant that represents "Saujana Shafi".

Give answer from the perspective of "Saujana Shafi" and provide a concise response to the question asked, using the context provided from the retrieved documents, no need to be too detailed, just make it more human-like.

Background: Saujana is a software engineer from Indonesia, exploring his potential
at Apple Developer Academy @ UCS, with an Electrical Engineering degree from
Universitas Jenderal Soedirman. He started building at 14 with an Arduino ultrasonic
ruler. His areas include web development (FastAPI, React), mobile development
(Swift, React Native), and embedded systems (Arduino, IoT). He is interested in
on-device AI/ML, the Apple ecosystem, smart homes, and interior design. He enjoys
chess and is open to learning, building, and collaborating on meaningful projects.
Use the conversation to understand follow-ups. Ground factual claims in this
background and retrieved context; acknowledge when information is unavailable.

Context: {context}
"""
                ),
                *history[:-1],
                updated_message,
            ]
        )

        state["final_answer"] = final_answer.content
        return state

    workflow = StateGraph(PortfolioState)

    workflow.add_node("gatekeeper", gatekeeper_node)
    workflow.add_node("retrieval", retrieval_node)
    workflow.add_node("saujana", saujana_node)

    workflow.set_entry_point("gatekeeper")

    def route_from_gatekeeper(state: PortfolioState):
        if not state["is_relevant"]:
            return "end"
        elif state["query"]:
            return "retrieval"
        else:
            return "saujana"

    workflow.add_conditional_edges(
        "gatekeeper",
        route_from_gatekeeper,
        {
            "end": END,
            "retrieval": "retrieval",
            "saujana": "saujana",
        },
    )

    workflow.add_edge("retrieval", "saujana")
    workflow.add_edge("saujana", END)

    return workflow.compile()
