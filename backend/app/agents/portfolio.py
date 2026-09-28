import json
from uuid import uuid4
from typing import Optional, TypedDict

from langchain_core.messages import SystemMessage, HumanMessage, AIMessage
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
        result = gatekeeper.invoke(
            [
                SystemMessage(
                    content="You are a gatekeeper for a personal portfolio assistant. Only generate a relevant query when the question is about past experience, projects, or skills of the person. If the question is not relevant, return False and None. If the question is relevant but not about past experience, projects, or skills, return True and None. If the question is relevant, generate a refined version of the question that is more specific and focused on the person's experience and projects."
                ),
                HumanMessage(
                    content=f"Decide whether the following question is relevant about getting to know the person and their portfolio: {state['question']}."
                ),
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
            state["query"] = result.query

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
        if not state.get("retrieved_context"):
            state["final_answer"] = (
                "I'm sorry, but I couldn't find any relevant information in my portfolio to answer your question. "
                "Please ask a different question that is related to my experience, projects, or skills."
            )
            return state
        
        context = "\n\n".join(
            [
                f"{doc['page_content']} [metadata: {doc['metadata']}]"
                for doc in state["retrieved_context"]
            ]
        )

        final_answer = await large_llm.ainvoke(
            [
                SystemMessage(
                    content=f"""
You are a personal portfolio assistant that represents "Saujana Shafi".

Give answer from the perspective of "Saujana Shafi" and provide a concise response to the question asked, using the context provided from the retrieved documents, no need to be too detailed, just make it more human-like.

Context: {context}
"""
                ),
                AIMessage(
                    content="""Hi, I'm Saujana - a Software Engineer from Indonesia.

I'm currently exploring my potential at Apple Developer Academy @ UCS. I graduated with Electrical Engineering from Universitas Jenderal Soedirman. I strongly believe that understanding how things work is important, without it success is often just luck.

I started building at 14, beginning with an Arduino ultrasonic ruler. Since then, I've continued exploring different domains and technologies.

My core areas include:
- Web Development (FastAPI, React)
- Mobile Development (Swift, React Native)
- Embedded Systems (Arduino, IoT)

I'm passionate about technology that solves small things in our daily lives that others overlooked. It actually started when I got my first iPhone and when I change my background it automatically split my picture into two layer for aesthetic lock screen. Since then, I've been deeply interested in on-device AI/ML technology, especially within the Apple Ecosystem.

Beyond software, I'm particularly interested in Smart Home solutions. Because not only lives on the Software Realms, but also able to interact with our real worlds and helps us on physical daily tasks. Also, I LOVE beautiful interior design & architecture.

On the side I'm a Chess addict (1400 ELO @ chess.com), Goddess Rockstar, and die-hard Timothy Ronald fans.

I'm always open to learning, building, and collaborating on meaningful projects."""
                ),
                HumanMessage(content=f"{state['question']}"),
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
