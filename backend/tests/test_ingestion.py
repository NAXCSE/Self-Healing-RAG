"""Ingestion unit tests: loading and chunking."""

from __future__ import annotations

import pytest

from app.ingestion.chunker import chunk_pages
from app.ingestion.loader import (
    EmptyDocumentError,
    UnsupportedFileTypeError,
    file_type_of,
    load_document,
)
from app.ingestion.security import FileValidationError, sanitize_filename, validate_upload


def test_load_txt():
    pages = load_document(b"hello world", "notes.txt")
    assert pages == [("hello world", None)]


def test_load_markdown():
    pages = load_document(b"# Title\n\nBody text.", "readme.md")
    assert len(pages) == 1
    assert "Title" in pages[0][0]
    assert pages[0][1] is None


def test_load_unsupported_type():
    with pytest.raises(UnsupportedFileTypeError):
        load_document(b"data", "archive.zip")


def test_load_empty_document():
    with pytest.raises(EmptyDocumentError):
        load_document(b"   ", "blank.txt")


def test_file_type_of():
    assert file_type_of("a.PDF") == "pdf"
    assert file_type_of("b.md") == "md"


def test_chunking_preserves_metadata_and_pages():
    pages = [("A" * 2500, 1), ("B" * 500, 2)]
    chunks = chunk_pages(
        pages, document_id="docX", filename="f.pdf", file_type="pdf"
    )
    assert len(chunks) >= 2
    # Page numbers preserved.
    assert any(c.metadata.page == 1 for c in chunks)
    assert any(c.metadata.page == 2 for c in chunks)
    # chunk_ids unique.
    ids = [c.metadata.chunk_id for c in chunks]
    assert len(ids) == len(set(ids))
    assert all(c.metadata.document_id == "docX" for c in chunks)


def test_sanitize_filename_blocks_traversal():
    assert sanitize_filename("../../etc/passwd") == "passwd"
    assert "/" not in sanitize_filename("a/b/c.txt")


def test_validate_upload_rejects_bad_extension():
    with pytest.raises(FileValidationError):
        validate_upload("evil.exe", 100)


def test_validate_upload_rejects_empty():
    with pytest.raises(FileValidationError):
        validate_upload("ok.txt", 0)
