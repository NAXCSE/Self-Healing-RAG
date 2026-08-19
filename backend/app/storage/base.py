"""Storage abstraction.

The rest of the application depends only on the :class:`StorageService`
protocol, never on a concrete backend. V1 ships :class:`LocalStorage`; a future
``S3Storage`` can be dropped in with the same interface and the ingestion /
RAG code will not change.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable


@runtime_checkable
class StorageService(Protocol):
    """Contract every storage backend must satisfy.

    Implementations persist raw uploaded file bytes and let callers retrieve
    or delete them by a stable relative key (e.g. ``"<document_id>__name.pdf"``).
    """

    def save(self, key: str, data: bytes) -> str:
        """Persist ``data`` under ``key``. Return a locator (path or URI)."""
        ...

    def read(self, key: str) -> bytes:
        """Return the bytes previously stored under ``key``."""
        ...

    def delete(self, key: str) -> bool:
        """Delete the object at ``key``. Return True if something was removed."""
        ...

    def exists(self, key: str) -> bool:
        """Return True if an object exists at ``key``."""
        ...

    def locator(self, key: str) -> str:
        """Return the backend-specific locator for ``key`` (no I/O)."""
        ...
