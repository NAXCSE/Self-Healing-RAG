"""No-op storage backend.

For deployments that don't need to keep original files after ingestion. The RAG
pipeline never reads originals back (retrieval uses Qdrant payloads), so on
free/ephemeral hosts we simply skip persistence entirely. Implements the same
:class:`StorageService` interface, so nothing else in the app changes.
"""

from __future__ import annotations

from app.storage.base import StorageService


class NoOpStorage(StorageService):
    def save(self, key: str, data: bytes) -> str:
        # Intentionally do nothing; return a synthetic locator.
        return f"noop://{key}"

    def read(self, key: str) -> bytes:
        raise FileNotFoundError(
            "NoOpStorage does not persist files; originals are not retained."
        )

    def delete(self, key: str) -> bool:
        return False

    def exists(self, key: str) -> bool:
        return False

    def locator(self, key: str) -> str:
        return f"noop://{key}"
