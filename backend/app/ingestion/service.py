"""Ingestion service — orchestrates the full document pipeline.

    validate -> store original -> extract text -> chunk -> embed -> Qdrant upsert

It depends only on abstractions:

* a :class:`StorageService` (local now, S3 later)
* the embedder (``app.retrieval.embeddings``)
* the vector store (``app.retrieval.qdrant``)

so the pipeline itself never changes when those backends are swapped.
"""

from __future__ import annotations

import uuid

from app.ingestion.chunker import chunk_pages
from app.ingestion.loader import file_type_of, load_document
from app.ingestion.security import sanitize_filename, validate_upload
from app.models.schemas import DocumentInfo, IngestResult
from app.retrieval.embeddings import get_embedder
from app.retrieval.qdrant import get_vector_store
from app.storage.base import StorageService
from app.storage.local import get_storage


class IngestionService:
    def __init__(self, storage: StorageService | None = None) -> None:
        self._storage = storage or get_storage()
        self._embedder = get_embedder()
        self._store = get_vector_store()

    def ingest(self, *, data: bytes, filename: str) -> IngestResult:
        """Run the full pipeline for a single uploaded file."""
        # 1. Validate (raises FileValidationError on bad input).
        validate_upload(filename, len(data))

        safe_name = sanitize_filename(filename)
        document_id = uuid.uuid4().hex
        file_type = file_type_of(safe_name)

        # 2. Persist the original file behind the storage interface. The key
        #    embeds the document_id so files never collide and can be deleted
        #    by id later.
        storage_key = f"{document_id}__{safe_name}"
        self._storage.save(storage_key, data)

        # 3. Extract text (raises on empty/corrupted/unsupported).
        pages = load_document(data, safe_name)

        # 4. Chunk with preserved metadata.
        chunks = chunk_pages(
            pages,
            document_id=document_id,
            filename=safe_name,
            file_type=file_type,
        )
        if not chunks:
            # Roll back the stored file so we don't leave orphans.
            self._storage.delete(storage_key)
            from app.ingestion.loader import EmptyDocumentError

            raise EmptyDocumentError("No chunks produced from document.")

        # 5. Embed all chunk texts in one batch.
        vectors = self._embedder.embed_texts([c.text for c in chunks])

        # 6. Upsert vectors + payloads into Qdrant.
        self._store.upsert_chunks(chunks, vectors)

        return IngestResult(
            document_id=document_id,
            filename=safe_name,
            file_type=file_type,
            chunks_created=len(chunks),
        )

    def list_documents(self) -> list[DocumentInfo]:
        """Return the set of indexed documents (derived from Qdrant payloads)."""
        return self._store.list_documents()

    def delete_document(self, document_id: str) -> bool:
        """Delete a document's vectors from Qdrant and its local file.

        Returns True if anything was removed.
        """
        removed_vectors = self._store.delete_document(document_id)

        # Remove the stored original(s). We stored under "<id>__<name>"; find
        # and delete any file matching this document_id prefix.
        removed_file = False
        # LocalStorage stores flat files; use its base dir to find the match.
        from app.storage.local import LocalStorage

        if isinstance(self._storage, LocalStorage):
            for path in self._storage._base.glob(f"{document_id}__*"):
                self._storage.delete(path.name)
                removed_file = True

        return removed_vectors or removed_file


def get_ingestion_service() -> IngestionService:
    return IngestionService()
