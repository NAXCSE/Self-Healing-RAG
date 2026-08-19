"""LangGraph nodes (Sections 12-17).

Each node takes the current :class:`RAGState` and returns a partial-state dict.
Every node appends a structured entry to the execution trace so the frontend
can show exactly how the system reached its answer (and whether it self-healed).
"""

from __future__ import annotations

from app.config import settings
from app.graph.state import RAGState
from app.llm.critic import critique as run_critique
from app.llm.generator import generate_answer
from app.llm.rewriter import rewrite_query
from app.models.schemas import CritiqueResult
from app.retrieval.retriever import get_retriever

REFUSAL_MESSAGE = (
    "I could not find sufficient information in the available documents to "
    "answer this reliably."
)


def _append_trace(state: RAGState, entry: dict) -> list[dict]:
    """Return a new trace list with ``entry`` appended."""
    trace = list(state.get("trace", []))
    trace.append(entry)
    return trace


def query_analyzer_node(state: RAGState) -> dict:
    """Node 1 — turn the raw question into an initial retrieval query.

    We keep simple questions unchanged (the spec warns against needless
    modification); the initial query is just the question. Real reformulation
    happens later in the rewriter, driven by critic feedback.
    """
    question = state["question"]
    query = question.strip()
    return {
        "query": query,
        "retry_count": state.get("retry_count", 0),
        "trace": _append_trace(state, {"step": "query_analysis", "status": "success"}),
    }


def retriever_node(state: RAGState) -> dict:
    """Node 2 — retrieve relevant chunks for the current query."""
    retriever = get_retriever()
    attempt = state.get("retry_count", 0) + 1
    documents = retriever.retrieve(state["query"])
    return {
        "documents": documents,
        "sources": documents,
        "trace": _append_trace(
            state,
            {
                "step": "retrieval",
                "attempt": attempt,
                "status": "success",
                "detail": {"chunks_retrieved": len(documents)},
            },
        ),
    }


def generator_node(state: RAGState) -> dict:
    """Node 3 — generate a grounded answer from the retrieved context."""
    attempt = state.get("retry_count", 0) + 1
    documents = state.get("documents", [])
    answer = generate_answer(state["question"], documents)
    return {
        "answer": answer,
        "trace": _append_trace(
            state,
            {"step": "generation", "attempt": attempt, "status": "success"},
        ),
    }


def critic_node(state: RAGState) -> dict:
    """Critique Agent — evaluate the answer and record structured flags."""
    attempt = state.get("retry_count", 0) + 1
    documents = state.get("documents", [])
    result: CritiqueResult = run_critique(
        state["question"], state.get("answer", ""), documents
    )
    return {
        "critique": result,
        "grounded": result.grounded,
        "retrieval_relevant": result.retrieval_relevant,
        "sufficient_evidence": result.sufficient_evidence,
        "trace": _append_trace(
            state,
            {
                "step": "critique",
                "attempt": attempt,
                "status": "success",
                "detail": {
                    "grounded": result.grounded,
                    "retrieval_relevant": result.retrieval_relevant,
                    "sufficient_evidence": result.sufficient_evidence,
                    "action": result.action,
                    "reason": result.reason,
                },
            },
        ),
    }


def rewriter_node(state: RAGState) -> dict:
    """Node — rewrite the query using critic feedback, then bump retry_count."""
    critique_result = state.get("critique")
    reason = critique_result.reason if critique_result else ""
    missing = critique_result.missing_information if critique_result else []
    attempt = state.get("retry_count", 0) + 1

    new_query = rewrite_query(
        question=state["question"],
        previous_query=state.get("query", state["question"]),
        reason=reason,
        missing_information=missing,
    )
    return {
        "query": new_query,
        # Increment AFTER a completed generate+critique cycle failed.
        "retry_count": state.get("retry_count", 0) + 1,
        "trace": _append_trace(
            state,
            {
                "step": "query_rewrite",
                "attempt": attempt,
                "status": "success",
                "detail": {"new_query": new_query},
            },
        ),
    }


def refuse_node(state: RAGState) -> dict:
    """Graceful refusal — replace the answer with an honest 'insufficient' reply."""
    return {
        "answer": REFUSAL_MESSAGE,
        "grounded": False,
        "status": "insufficient_evidence",
        "trace": _append_trace(
            state,
            {"step": "refusal", "status": "insufficient_evidence"},
        ),
    }


def finalize_node(state: RAGState) -> dict:
    """Mark a successful answer as the final state."""
    return {
        "status": "answered",
        "trace": _append_trace(state, {"step": "final_answer", "status": "success"}),
    }
