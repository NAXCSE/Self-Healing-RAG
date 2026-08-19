"""Semantic retriever.

The single entry point the RAG graph uses to fetch context. It embeds the
query with the SAME embedding model used at ingestion time, then performs a
threshold-filtered similarity search in Qdrant. It returns only what the LLM
needs (chunk text + citation metadata + score) — no unnecessary payload.
"""

from __future__ import annotations

from app.config import settings
from app.models.schemas import RetrievedSource
from app.retrieval.embeddings import get_embedder
from app.retrieval.qdrant import get_vector_store


class Retriever:
    def __init__(self) -> None:
        self._embedder = get_embedder()
        self._store = get_vector_store()

    def retrieve(
        self,
        query: str,
        *,
        top_k: int | None = None,
        score_threshold: float | None = None,
    ) -> list[RetrievedSource]:
        """Return the most relevant chunks for ``query``."""
        query_vector = self._embedder.embed_query(query)
        return self._store.search(
            query_vector,
            top_k=top_k if top_k is not None else settings.top_k,
            score_threshold=(
                score_threshold
                if score_threshold is not None
                else settings.similarity_threshold
            ),
        )


def get_retriever() -> Retriever:
    return Retriever()
