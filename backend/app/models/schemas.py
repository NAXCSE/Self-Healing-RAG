"""Shared Pydantic models used across ingestion, retrieval, the graph, and API.

Keeping these in one module prevents drift between layers: a chunk produced by
ingestion is the same shape the retriever returns and the API serialises.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

# --- Ingestion / chunks -----------------------------------------------------


class ChunkMetadata(BaseModel):
    """Metadata attached to every chunk and stored in the Qdrant payload."""

    document_id: str
    filename: str
    file_type: str  # "pdf" | "txt" | "md"
    page: int | None = None  # 1-based page number for PDFs; None otherwise
    chunk_id: str  # unique per chunk, e.g. "<document_id>:<index>"


class Chunk(BaseModel):
    """A single unit of text to embed and store, plus its metadata."""

    text: str
    metadata: ChunkMetadata


# --- Retrieval --------------------------------------------------------------


class RetrievedSource(BaseModel):
    """A retrieved chunk with its similarity score, shown to the user."""

    document_id: str
    filename: str
    file_type: str
    page: int | None = None
    chunk_id: str
    text: str
    score: float


# --- Documents (registry) ---------------------------------------------------


class DocumentInfo(BaseModel):
    """Summary of an indexed document, returned by GET /documents."""

    document_id: str
    filename: str
    file_type: str
    chunks_created: int


class IngestResult(BaseModel):
    """Return value of the ingestion service / POST /documents."""

    document_id: str
    filename: str
    file_type: str
    chunks_created: int
    status: str = "indexed"


# --- Critique ---------------------------------------------------------------


class CritiqueResult(BaseModel):
    """Structured, validated output of the Critique Agent (Section 14)."""

    grounded: bool
    retrieval_relevant: bool
    sufficient_evidence: bool
    confidence: float = Field(ge=0.0, le=1.0)
    unsupported_claims: list[str] = Field(default_factory=list)
    missing_information: list[str] = Field(default_factory=list)
    reason: str = ""
    action: Literal["PASS", "RETRY", "REFUSE"] = "RETRY"


# --- API I/O ----------------------------------------------------------------


class QueryRequest(BaseModel):
    question: str = Field(min_length=1)


class TraceStep(BaseModel):
    """One entry in the execution trace (kept permissive on purpose)."""

    step: str
    attempt: int | None = None
    status: str | None = None
    # Free-form extras (chunks_retrieved, grounded flags, etc.)
    detail: dict = Field(default_factory=dict)


class QueryResponse(BaseModel):
    answer: str
    grounded: bool
    retrieval_relevant: bool
    sufficient_evidence: bool
    retry_count: int
    status: str  # "answered" | "insufficient_evidence"
    sources: list[RetrievedSource] = Field(default_factory=list)
    trace: list[dict] = Field(default_factory=list)
