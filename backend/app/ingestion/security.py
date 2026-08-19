"""Small security helpers for the ingestion boundary (Section 34).

* sanitise filenames (strip directory components, dangerous characters)
* validate extension and size
"""

from __future__ import annotations

import re
from pathlib import Path

from app.config import settings


class FileValidationError(ValueError):
    """Raised when an uploaded file fails a security/validation check."""


_SAFE_CHARS = re.compile(r"[^A-Za-z0-9._-]+")


def sanitize_filename(filename: str) -> str:
    """Return a safe, flat filename.

    Strips any directory components and replaces unsafe characters. Prevents
    path traversal by keeping only the final name component.
    """
    # Keep only the final path component (defeats "../../etc/passwd").
    name = Path(filename).name
    # Collapse unsafe characters to underscores.
    name = _SAFE_CHARS.sub("_", name).strip("._") or "upload"
    return name


def validate_upload(filename: str, size: int) -> str:
    """Validate extension and size. Return the normalised extension.

    Raises :class:`FileValidationError` on any violation.
    """
    ext = Path(filename).suffix.lower()
    if ext not in settings.allowed_extensions:
        allowed = ", ".join(sorted(settings.allowed_extensions))
        raise FileValidationError(f"Unsupported file type {ext!r}. Allowed: {allowed}")
    if size <= 0:
        raise FileValidationError("Uploaded file is empty.")
    if size > settings.max_upload_bytes:
        mb = settings.max_upload_bytes / (1024 * 1024)
        raise FileValidationError(f"File too large. Max allowed is {mb:.0f} MB.")
    return ext
