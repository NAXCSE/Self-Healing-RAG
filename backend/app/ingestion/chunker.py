"""Chunking: split extracted page text into overlapping chunks.

Uses LangChain's ``RecursiveCharacterTextSplitter`` with sizes configured via
``.env``. Source metadata (document_id, filename, file_type, page) is preserved
on every chunk, and each chunk gets a stable unique ``chunk_id``.
"""

from __future__ import annotations

from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.config import settings
from app.models.schemas import Chunk, ChunkMetadata


def _splitter() -> RecursiveCharacterTextSplitter:
    return RecursiveCharacterTextSplitter(
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
        # Split on progressively finer boundaries; keeps sentences intact
        # where possible.
        separators=["\n\n", "\n", ". ", " ", ""],
        length_function=len,
    )


def chunk_pages(
    pages: list[tuple[str, int | None]],
    *,
    document_id: str,
    filename: str,
    file_type: str,
) -> list[Chunk]:
    """Split ``(text, page)`` pairs into a flat list of :class:`Chunk`.

    ``chunk_id`` is globally unique within a document as
    ``"<document_id>:<running_index>"``.
    """
    splitter = _splitter()
    chunks: list[Chunk] = []
    running_index = 0

    for text, page in pages:
        for piece in splitter.split_text(text):
            piece = piece.strip()
            if not piece:
                continue
            chunk_id = f"{document_id}:{running_index}"
            chunks.append(
                Chunk(
                    text=piece,
                    metadata=ChunkMetadata(
                        document_id=document_id,
                        filename=filename,
                        file_type=file_type,
                        page=page,
                        chunk_id=chunk_id,
                    ),
                )
            )
            running_index += 1

    return chunks
