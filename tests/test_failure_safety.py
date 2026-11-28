"""Tests that upstream failures preserve published JSON and metadata."""

import pytest

from scripts.common.cache import FileCache
from scripts.common.filesystem import read_json, write_json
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
