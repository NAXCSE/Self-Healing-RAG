"""LangGraph state definition (Section 11).

A strongly-typed TypedDict carried through every node. Nodes return partial
dicts that LangGraph merges into this state.
"""

from __future__ import annotations

from typing import TypedDict

from app.models.schemas import CritiqueResult, RetrievedSource


class RAGState(TypedDict, total=False):
    # Inputs
    question: str
    max_retries: int

    # Working values
    query: str
    documents: list[RetrievedSource]
    answer: str
    critique: CritiqueResult

    # Critic-derived flags (mirrored to the top level for convenient routing
    # and for the API response).
    grounded: bool
    retrieval_relevant: bool
    sufficient_evidence: bool

    # Loop control
    retry_count: int

    # Outputs
    status: str  # "answered" | "insufficient_evidence"
    sources: list[RetrievedSource]
    trace: list[dict]
