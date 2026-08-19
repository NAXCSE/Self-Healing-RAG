"""LangGraph workflow assembly (Sections 2B, 11-17).

Wires the nodes and conditional edges into a stateful, cyclic graph:

    analyze -> retrieve -> generate -> critic -> [route]
        route: PASS   -> finalize -> END
               RETRY  -> rewrite -> retrieve (the self-healing cycle)
               REFUSE -> refuse   -> END

The graph is compiled once and reused.
"""

from __future__ import annotations

from functools import lru_cache

from langgraph.graph import END, StateGraph

from app.config import settings
from app.graph.edges import route_after_critic
from app.graph.nodes import (
    critic_node,
    finalize_node,
    generator_node,
    query_analyzer_node,
    refuse_node,
    retriever_node,
    rewriter_node,
)
from app.graph.state import RAGState
from app.models.schemas import QueryResponse


def build_graph():
    """Construct and compile the RAG state graph."""
    g = StateGraph(RAGState)

    g.add_node("analyze", query_analyzer_node)
    g.add_node("retrieve", retriever_node)
    g.add_node("generate", generator_node)
    g.add_node("critic", critic_node)
    g.add_node("rewrite", rewriter_node)
    g.add_node("refuse", refuse_node)
    g.add_node("finalize", finalize_node)

    g.set_entry_point("analyze")
    g.add_edge("analyze", "retrieve")
    g.add_edge("retrieve", "generate")
    g.add_edge("generate", "critic")

    # Conditional routing after the critic.
    g.add_conditional_edges(
        "critic",
        route_after_critic,
        {
            "finalize": "finalize",
            "rewrite": "rewrite",
            "refuse": "refuse",
        },
    )

    # The self-healing cycle: rewrite feeds back into retrieval.
    g.add_edge("rewrite", "retrieve")

    g.add_edge("finalize", END)
    g.add_edge("refuse", END)

    return g.compile()


@lru_cache
def get_compiled_graph():
    """Return the cached compiled graph."""
    return build_graph()


def run_workflow(question: str) -> QueryResponse:
    """Execute the full workflow for a question and return a typed response."""
    graph = get_compiled_graph()
    initial: RAGState = {
        "question": question,
        "max_retries": settings.max_retries,
        "retry_count": 0,
        "trace": [],
    }
    final: RAGState = graph.invoke(initial)

    critique = final.get("critique")
    return QueryResponse(
        answer=final.get("answer", ""),
        grounded=bool(final.get("grounded", False)),
        retrieval_relevant=bool(final.get("retrieval_relevant", False)),
        sufficient_evidence=bool(final.get("sufficient_evidence", False)),
        retry_count=int(final.get("retry_count", 0)),
        status=final.get("status", "answered"),
        sources=final.get("sources", []),
        trace=final.get("trace", []),
    )
