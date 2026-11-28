"""Tests for the persistent JSON file cache."""

from datetime import timedelta

from scripts.common.cache import FileCache


def test_cache_round_trip_and_clear(tmp_path) -> None:
    """Values are written, retrieved, and removed from the cache."""
    cache = FileCache(tmp_path)
    cache.set("article:1", {"content": "text"})

    assert cache.get("article:1") == {"content": "text"}
    cache.clear("article:1")
    assert cache.get("article:1") is None


def test_cache_ttl_expires_old_file(tmp_path) -> None:
    """Expired cache entries are discarded."""
    cache = FileCache(tmp_path)
    cache.set("stale", {"value": 1})

    assert cache.get("stale", ttl=timedelta(seconds=-1)) is None
