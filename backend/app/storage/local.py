"""Local filesystem implementation of :class:`StorageService`.

Files are stored flat under the configured upload directory. Keys are treated
as opaque single-segment names; any attempt to escape the upload directory
(path traversal) is rejected. This is the only place that knows about the
local disk layout.
"""

from __future__ import annotations

from pathlib import Path

from app.config import settings
from app.storage.base import StorageService


class LocalStorage(StorageService):
    def __init__(self, base_dir: str | Path | None = None) -> None:
        self._base = Path(base_dir or settings.upload_dir).resolve()
        self._base.mkdir(parents=True, exist_ok=True)

    def _resolve(self, key: str) -> Path:
        """Resolve ``key`` to an absolute path *inside* the base dir.

        Guards against path traversal: the resolved path must remain within
        the configured upload directory. Uses ``Path.relative_to`` so the check
        is correct on both POSIX and Windows (no hardcoded separator).
        """
        candidate = (self._base / key).resolve()
        try:
            # Raises ValueError if candidate is not within self._base.
            candidate.relative_to(self._base)
        except ValueError:
            raise ValueError(
                f"Illegal storage key (path traversal): {key!r}"
            ) from None
        return candidate

    def save(self, key: str, data: bytes) -> str:
        path = self._resolve(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return str(path)

    def read(self, key: str) -> bytes:
        return self._resolve(key).read_bytes()

    def delete(self, key: str) -> bool:
        path = self._resolve(key)
        if path.exists():
            path.unlink()
            return True
        return False

    def exists(self, key: str) -> bool:
        return self._resolve(key).exists()

    def locator(self, key: str) -> str:
        return str(self._resolve(key))


def get_storage() -> StorageService:
    """Factory for the active storage backend, selected by config.

    ``STORAGE_BACKEND=local`` -> persist to disk (dev).
    ``STORAGE_BACKEND=noop``  -> skip persistence (lean production).
    """
    from app.config import settings

    if settings.storage_backend.lower().strip() == "noop":
        from app.storage.noop import NoOpStorage

        return NoOpStorage()
    return LocalStorage()
