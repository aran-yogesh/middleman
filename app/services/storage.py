"""Blob storage behind a small interface so we can swap local -> S3 later."""

import uuid
from pathlib import Path

from app.config import get_settings


class StorageService:
    """Saves and reads uploaded files. Local-disk implementation for now."""

    def __init__(self, base_dir: str | None = None) -> None:
        self.base_dir = Path(base_dir or get_settings().storage_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def save(self, filename: str, data: bytes) -> str:
        """Writes bytes under a unique key and returns the stored path."""
        key = f"{uuid.uuid4().hex}_{filename}"
        path = self.base_dir / key
        path.write_bytes(data)
        return str(path)

    def read(self, path: str) -> bytes:
        """Reads back the bytes stored at a path."""
        return Path(path).read_bytes()


def get_storage() -> StorageService:
    """FastAPI dependency returning a StorageService."""
    return StorageService()
