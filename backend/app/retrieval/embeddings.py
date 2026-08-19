"""Embedding provider (API-based).

Embeddings are produced by a hosted API rather than a local model, which keeps
the backend lightweight (no torch / sentence-transformers) so it runs on small
free-tier hosts.

The default provider is NVIDIA NIM, which exposes an OpenAI-compatible endpoint,
so we use the standard ``openai`` client pointed at NVIDIA's base URL. Provider
and model are configured via ``.env``; adding another OpenAI-compatible
embedding provider later is just different base_url/model values.

NVIDIA embedding models distinguish the *type* of text being embedded
("query" vs "passage"), which maps cleanly onto our two methods.
"""

from __future__ import annotations

from functools import lru_cache

from openai import OpenAI

from app.config import settings


class EmbeddingError(RuntimeError):
    """Raised when the embedding API cannot be used."""


class Embedder:
    """OpenAI-compatible embedding client (NVIDIA NIM by default)."""

    def __init__(self) -> None:
        if not settings.embedding_api_key:
            raise EmbeddingError(
                "EMBEDDING_API_KEY is not set. Add it to your .env file."
            )
        self._client = OpenAI(
            api_key=settings.embedding_api_key,
            base_url=settings.embedding_base_url,
        )
        self._model = settings.embedding_model
        self._dimension = settings.embedding_dimension

    @property
    def dimension(self) -> int:
        """Vector dimensionality (must match the configured model)."""
        return self._dimension

    def _embed(self, texts: list[str], input_type: str) -> list[list[float]]:
        """Call the embeddings endpoint.

        ``input_type`` is "passage" for documents or "query" for search
        queries — NVIDIA uses this to optimise retrieval. It is passed via
        extra_body; providers that ignore it are unaffected.
        """
        if not texts:
            return []
        resp = self._client.embeddings.create(
            model=self._model,
            input=texts,
            extra_body={"input_type": input_type, "truncate": "END"},
        )
        # Preserve input order.
        return [item.embedding for item in resp.data]

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """Embed document chunks (passage type)."""
        return self._embed(texts, input_type="passage")

    def embed_query(self, text: str) -> list[float]:
        """Embed a single query string (query type)."""
        result = self._embed([text], input_type="query")
        return result[0] if result else []


@lru_cache
def get_embedder() -> Embedder:
    """Return the cached process-wide embedder."""
    return Embedder()
