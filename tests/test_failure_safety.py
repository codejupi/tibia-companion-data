"""Tests that upstream failures preserve published JSON and metadata."""

import pytest

from scripts.common.cache import FileCache
from scripts.common.filesystem import read_json, write_json
from scripts.boosted.update import publish_boosted_update
from scripts.news.tibiadata_adapter import TibiaDataError
from scripts.news.update import publish_news_update


class UnavailableAdapter:
    """Simulate TibiaData being temporarily unavailable."""

    def fetch_news_list(self):
        """Raise before any update data can be written."""
        raise TibiaDataError("upstream unavailable")


def test_upstream_failure_preserves_news_and_metadata(tmp_path) -> None:
    """A failed list request leaves both published files and timestamps intact."""
    previous_news = {
        "updated_at": "2026-11-27T12:00:00Z",
        "count": 1,
        "items": [{
            "id": "1",
            "title": "Existing",
            "category": "news",
            "date": "2026-11-27",
            "thumbnail": "",
            "url": "https://www.tibia.com/news/?id=1",
            "content": "<p>Retained</p>",
        }],
    }
    previous_metadata = {
        "api_version": 1,
        "generated_at": "2026-11-27T12:00:00Z",
        "modules": {"news": "2026-11-27T12:00:00Z"},
    }
    write_json(tmp_path / "news.json", previous_news)
    write_json(tmp_path / "metadata.json", previous_metadata)
    original_news = read_json(tmp_path / "news.json")
    original_metadata = read_json(tmp_path / "metadata.json")

    with pytest.raises(TibiaDataError, match="unavailable"):
        publish_news_update(
            tmp_path,
            FileCache(tmp_path / "cache"),
            UnavailableAdapter(),
            {},
        )

    assert read_json(tmp_path / "news.json") == original_news
    assert read_json(tmp_path / "metadata.json") == original_metadata


def test_boosted_boss_failure_preserves_published_files_and_cache(tmp_path) -> None:
    """A failure on the second endpoint cannot publish a partial Boosted update."""
    from scripts.common.cache import FileCache

    previous_boosted = {
        "updated_at": "2026-11-27T12:00:00Z",
        "creature": {"name": "Old creature", "race": "old", "image_url": ""},
        "boss": {"name": "Old boss", "image_url": ""},
    }
    previous_metadata = {
        "api_version": 1,
        "generated_at": "2026-11-27T12:00:00Z",
        "modules": {"boosted": "2026-11-27T12:00:00Z"},
    }
    write_json(tmp_path / "boosted.json", previous_boosted)
    write_json(tmp_path / "metadata.json", previous_metadata)

    class BossUnavailableAdapter:
        def fetch_boosted_creature(self):
            return {"name": "New creature", "race": "new", "image_url": ""}

        def fetch_boosted_boss(self):
            raise TibiaDataError("boss endpoint unavailable")

    cache = FileCache(tmp_path / "cache")
    with pytest.raises(TibiaDataError, match="boss endpoint unavailable"):
        publish_boosted_update(tmp_path, cache, BossUnavailableAdapter())

    assert read_json(tmp_path / "boosted.json") == previous_boosted
    assert read_json(tmp_path / "metadata.json") == previous_metadata
    assert cache.get("boosted_snapshot") is None
