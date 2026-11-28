"""Tests for public API JSON generation."""

from scripts.common.filesystem import read_json, write_json
from scripts.news.models import NewsItem
from scripts.news.update import build_news_payload


def test_news_generator_payload_schema(tmp_path) -> None:
    """Generated News payload has the documented v1 keys and item count."""
    items = [NewsItem("1", "A", "news", "2026-11-28", "", "url", "<p>Hi</p>")]
    payload = build_news_payload(items, "2026-11-28T12:00:00Z")
    destination = tmp_path / "news.json"

    write_json(destination, payload)

    assert read_json(destination) == {
        "updated_at": "2026-11-28T12:00:00Z",
        "count": 1,
        "items": [items[0].to_dict()],
    }
