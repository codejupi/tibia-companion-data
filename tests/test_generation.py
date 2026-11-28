"""Tests for public API JSON generation."""

from datetime import datetime
from zoneinfo import ZoneInfo

from scripts.common.cache import FileCache
from scripts.common.filesystem import read_json, write_json
from scripts.boosted.update import build_boosted_payload, publish_boosted_update
from scripts.news.models import NewsItem
from scripts.news.update import build_news_payload
from scripts.rashid.update import build_rashid_payload, publish_rashid_update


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


def test_boosted_generator_payload_and_cache(tmp_path) -> None:
    """Boosted publication has the creature/boss schema and reuses a fresh cache."""
    creature = {
        "name": "Lamassu",
        "race": "lamassu",
        "image_url": "https://static.tibia.com/lamassu.gif",
    }
    boss = {
        "name": "Dragon Pack",
        "image_url": "https://static.tibia.com/dragon-pack.gif",
    }
    stamp = "2026-11-28T12:00:00Z"
    assert build_boosted_payload(creature, boss, stamp) == {
        "updated_at": stamp,
        "creature": creature,
        "boss": boss,
    }

    class FakeAdapter:
        def fetch_boosted_creature(self):
            return creature

        def fetch_boosted_boss(self):
            return boss

    cache = FileCache(tmp_path / "cache")
    payload, cache_hit = publish_boosted_update(tmp_path, cache, FakeAdapter())
    destination = tmp_path / "boosted.json"

    assert payload["creature"] == creature
    assert payload["boss"] == boss
    assert payload["updated_at"] != ""
    assert cache_hit is False
    assert read_json(destination) == payload

    class UnusedAdapter:
        def fetch_boosted_creature(self):
            raise AssertionError("fresh cache should avoid an upstream request")

        def fetch_boosted_boss(self):
            raise AssertionError("fresh cache should avoid an upstream request")

    cached_payload, cache_hit = publish_boosted_update(
        tmp_path,
        cache,
        UnusedAdapter(),
    )

    assert cache_hit is True
    assert cached_payload == payload


def test_rashid_generator_payload_schema() -> None:
    """Rashid payload exposes its update time, NPC name, and scheduled city."""
    now = datetime(2026, 11, 28, 12, 0, tzinfo=ZoneInfo("Europe/Berlin"))

    payload = build_rashid_payload("2026-11-28T11:00:00Z", now)

    assert payload == {
        "updated_at": "2026-11-28T11:00:00Z",
        "name": "Rashid",
        "city": "Edron",
    }


def test_rashid_publication_writes_json_and_metadata(tmp_path) -> None:
    """Rashid generation publishes its payload and module timestamp."""
    now = datetime(2026, 11, 28, 12, 0, tzinfo=ZoneInfo("Europe/Berlin"))

    payload = publish_rashid_update(tmp_path, now=now)

    assert read_json(tmp_path / "rashid.json") == payload
    metadata = read_json(tmp_path / "metadata.json")
    assert metadata["modules"]["rashid"] == payload["updated_at"]
