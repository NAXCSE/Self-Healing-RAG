"""Text extraction for supported file types.

Each loader returns a list of ``(text, page)`` pairs:

* PDF  -> one entry per page, ``page`` is the 1-based page number.
* TXT  -> a single entry, ``page`` is ``None``.
* MD   -> a single entry, ``page`` is ``None``.

Downstream chunking preserves the ``page`` value so PDF citations can point at
a specific page.
"""

from __future__ import annotations

import io
from pathlib import Path

from pypdf import PdfReader


class UnsupportedFileTypeError(ValueError):
    """Raised when a file extension is not one of the supported types."""


class EmptyDocumentError(ValueError):
    """Raised when a document contains no extractable text."""


class CorruptedFileError(ValueError):
    """Raised when a file cannot be parsed (e.g. a broken PDF)."""


def _load_pdf(data: bytes) -> list[tuple[str, int | None]]:
    try:
        reader = PdfReader(io.BytesIO(data))
    except Exception as exc:  # pypdf raises a variety of parse errors
        raise CorruptedFileError("Could not read PDF file.") from exc

    pages: list[tuple[str, int | None]] = []
    for i, page in enumerate(reader.pages, start=1):
        try:
            text = page.extract_text() or ""
        except Exception:
            text = ""
        if text.strip():
            pages.append((text, i))
    return pages


def _load_text(data: bytes) -> list[tuple[str, int | None]]:
    text = data.decode("utf-8", errors="replace")
    return [(text, None)] if text.strip() else []


def load_document(data: bytes, filename: str) -> list[tuple[str, int | None]]:
    """Extract text from raw bytes based on the file extension.

    Returns a list of ``(text, page)`` pairs. Raises on unsupported type,
    corruption, or an empty document.
    """
    ext = Path(filename).suffix.lower()

    if ext == ".pdf":
        pages = _load_pdf(data)
    elif ext in (".txt", ".md"):
        pages = _load_text(data)
    else:
        raise UnsupportedFileTypeError(f"Unsupported file type: {ext!r}")

    if not pages:
        raise EmptyDocumentError("Document contains no extractable text.")
    return pages


def file_type_of(filename: str) -> str:
    """Return the short file-type label ('pdf' | 'txt' | 'md')."""
    return Path(filename).suffix.lower().lstrip(".")
