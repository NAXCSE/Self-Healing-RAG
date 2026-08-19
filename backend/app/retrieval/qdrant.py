"""Qdrant vector store.

Owns all interaction with Qdrant: connecting, auto-creating the collection
(sized to the embedder's vector dimension), upserting chunks with their
payloads, similarity search, listing indexed documents, and deleting a
document's vectors.

Payload schema (Section 5) stored per point:
    document_id, filename, file_type, page, chunk_id, text

The payload leaves room for a future ``user_id`` / ``session_id`` field for
multi-tenant isolation without a migration.
"""

from __future__ import annotations

import uuid
from functools import lru_cache

from qdrant_client import QdrantClient
from qdrant_client.http import models as qm

from app.config import settings
from app.models.schemas import Chunk, DocumentInfo, RetrievedSource
from app.retrieval.embeddings import get_embedder


class QdrantUnavailableError(RuntimeError):
    """Raised when Qdrant cannot be reached."""


def _point_id(chunk_id: str) -> str:
    """Deterministic UUID for a chunk_id so re-ingesting is idempotent."""
    return str(uuid.uuid5(uuid.NAMESPACE_URL, chunk_id))


class VectorStore:
    def __init__(self) -> None:
        try:
            self._client = QdrantClient(
                url=settings.qdrant_url,
                api_key=settings.qdrant_api_key or None,
                timeout=30.0,
            )
        except Exception as exc:  # pragma: no cover - connection setup
            raise QdrantUnavailableError(str(exc)) from exc
        self._collection = settings.qdrant_collection
        self._ensure_collection()

    # --- collection management ---------------------------------------------

    def _ensure_collection(self) -> None:
        """Create the collection if it does not already exist."""
        try:
            exists = self._client.collection_exists(self._collection)
        except Exception as exc:
            raise QdrantUnavailableError(
                f"Could not reach Qdrant at {settings.qdrant_url}: {exc}"
            ) from exc

        if not exists:
            dim = get_embedder().dimension
            self._client.create_collection(
                collection_name=self._collection,
                vectors_config=qm.VectorParams(
                    size=dim, distance=qm.Distance.COSINE
                ),
            )

        # A payload index on document_id is REQUIRED to filter by it (delete a
        # document, existence checks). Qdrant Cloud rejects filtered ops without
        # it. Safe to call repeatedly; ignore "already exists" errors.
        try:
            self._client.create_payload_index(
                collection_name=self._collection,
                field_name="document_id",
                field_schema=qm.PayloadSchemaType.KEYWORD,
            )
        except Exception:
            pass

    # --- writes -------------------------------------------------------------

    def upsert_chunks(self, chunks: list[Chunk], vectors: list[list[float]]) -> None:
        """Upsert chunks and their vectors as Qdrant points."""
        if len(chunks) != len(vectors):
            raise ValueError("chunks and vectors length mismatch")
        if not chunks:
            return

        points: list[qm.PointStruct] = []
        for chunk, vector in zip(chunks, vectors):
            md = chunk.metadata
            points.append(
                qm.PointStruct(
                    id=_point_id(md.chunk_id),
                    vector=vector,
                    payload={
                        "document_id": md.document_id,
                        "filename": md.filename,
                        "file_type": md.file_type,
                        "page": md.page,
                        "chunk_id": md.chunk_id,
                        "text": chunk.text,
                    },
                )
            )
        self._client.upsert(collection_name=self._collection, points=points)

    def delete_document(self, document_id: str) -> bool:
        """Delete all points belonging to ``document_id``. True if any existed."""
        existed = self._document_exists(document_id)
        self._client.delete(
            collection_name=self._collection,
            points_selector=qm.FilterSelector(
                filter=qm.Filter(
                    must=[
                        qm.FieldCondition(
                            key="document_id",
                            match=qm.MatchValue(value=document_id),
                        )
                    ]
                )
            ),
        )
        return existed

    # --- reads --------------------------------------------------------------

    def search(
        self, query_vector: list[float], *, top_k: int, score_threshold: float
    ) -> list[RetrievedSource]:
        """Semantic search returning sources above the score threshold."""
        results = self._client.query_points(
            collection_name=self._collection,
            query=query_vector,
            limit=top_k,
            score_threshold=score_threshold,
            with_payload=True,
        ).points

        sources: list[RetrievedSource] = []
        for point in results:
            payload = point.payload or {}
            sources.append(
                RetrievedSource(
                    document_id=payload.get("document_id", ""),
                    filename=payload.get("filename", ""),
                    file_type=payload.get("file_type", ""),
                    page=payload.get("page"),
                    chunk_id=payload.get("chunk_id", ""),
                    text=payload.get("text", ""),
                    score=float(point.score),
                )
            )
        return sources

    def list_documents(self) -> list[DocumentInfo]:
        """Aggregate indexed documents by scrolling all payloads."""
        counts: dict[str, DocumentInfo] = {}
        offset = None
        while True:
            records, offset = self._client.scroll(
                collection_name=self._collection,
                limit=256,
                offset=offset,
                with_payload=True,
                with_vectors=False,
            )
            for rec in records:
                payload = rec.payload or {}
                doc_id = payload.get("document_id")
                if not doc_id:
                    continue
                if doc_id not in counts:
                    counts[doc_id] = DocumentInfo(
                        document_id=doc_id,
                        filename=payload.get("filename", ""),
                        file_type=payload.get("file_type", ""),
                        chunks_created=0,
                    )
                counts[doc_id].chunks_created += 1
            if offset is None:
                break
        return sorted(counts.values(), key=lambda d: d.filename.lower())

    def _document_exists(self, document_id: str) -> bool:
        records, _ = self._client.scroll(
            collection_name=self._collection,
            limit=1,
            scroll_filter=qm.Filter(
                must=[
                    qm.FieldCondition(
                        key="document_id",
                        match=qm.MatchValue(value=document_id),
                    )
                ]
            ),
            with_payload=False,
            with_vectors=False,
        )
        return len(records) > 0

    def health(self) -> bool:
        """Return True if Qdrant is reachable."""
        try:
            self._client.get_collections()
            return True
        except Exception:
            return False


@lru_cache
def get_vector_store() -> VectorStore:
    """Return the cached process-wide vector store."""
    return VectorStore()
