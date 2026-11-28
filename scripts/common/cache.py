"""Simple JSON file cache with optional expiration."""

from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from scripts.common.filesystem import read_json, write_json


class FileCache:
    """Store JSON values on disk, optionally expiring them after a TTL."""

    def __init__(self, directory: Path | str = ".cache") -> None:
        self.directory = Path(directory)

    def _path(self, key: str) -> Path:
        """Resolve a cache key to a JSON path."""
        safe_key = "".join(
            char if char.isalnum() or char in "-_" else "_" for char in key
        )
        return self.directory / f"{safe_key}.json"

    def get(
        self,
        key: str,
        ttl: timedelta | None = None,
        *,
        default: Any = None,
    ) -> Any | None:
        """Return a cached value, or None when absent or expired."""
        path = self._path(key)
        if not path.is_file():
            return default
        if ttl is not None:
            modified = datetime.fromtimestamp(path.stat().st_mtime, UTC)
            if datetime.now(UTC) - modified > ttl:
                path.unlink(missing_ok=True)
                return default
        return read_json(path)

    def set(self, key: str, value: Any) -> None:
        """Save a value in the file cache."""
        write_json(self._path(key), value)

    def clear(self, key: str) -> None:
        """Remove a cached key if it exists."""
        self._path(key).unlink(missing_ok=True)
