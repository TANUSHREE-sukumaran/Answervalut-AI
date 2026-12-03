
from typing import TypedDict

from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver

from backend.app.retrieval.hybrid_retriever import (
    hybrid_search_and_rerank
)

from backend.app.retrieval.reranker import load_reranker

from backend.app.generation.answer_generator import (
    get_groq_client,
    generate_answer
)


class RAGState(TypedDict):
    query: str
    document_id: str
    chunks: list[dict]
    answer: str


# Load models and clients once.
reranker_model = load_reranker()
groq_client = get_groq_client()


def retrieve_node(state: RAGState):
    """Retrieve relevant chunks from the selected PDF."""

    query = state["query"]
    document_id = state["document_id"]

    final_chunks = hybrid_search_and_rerank(
        query=query,
        document_id=document_id,
        reranker_model=reranker_model,
        top_k=10
    )

    return {"chunks": final_chunks}


def generate_node(state: RAGState):
    """Generate an answer using retrieved PDF chunks."""

    answer = generate_answer(
        query=state["query"],
        retrieved_chunks=state["chunks"],
        client=groq_client
    )

    return {"answer": answer}


def build_rag_graph():
    """Build the RAG workflow with checkpointing."""

    graph_builder = StateGraph(RAGState)

    graph_builder.add_node("retrieve", retrieve_node)
    graph_builder.add_node("generate", generate_node)

    graph_builder.add_edge(START, "retrieve")
    graph_builder.add_edge("retrieve", "generate")
    graph_builder.add_edge("generate", END)

    memory = MemorySaver()

    return graph_builder.compile(checkpointer=memory)


# Build one graph instance for the application.
rag_graph = build_rag_graph()


def stream_rag_response(
    query: str,
    thread_id: str,
    document_id: str
):
    """Execute the RAG workflow for a specific document."""

    config = {
        "configurable": {
            "thread_id": thread_id
        }
    }

    initial_state = {
        "query": query,
        "document_id": document_id,
        "chunks": [],
        "answer": ""
    }

    for event in rag_graph.stream(
        initial_state,
        config=config,
        stream_mode="updates"
    ):
        yield event
