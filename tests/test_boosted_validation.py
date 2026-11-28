"""Tests that Boosted publication rejects empty or incomplete data."""

import pytest

from scripts.common.cache import FileCache
from scripts.common.filesystem import write_json
from scripts.boosted.update import publish_boosted_update, validate_boosted_file
from scripts.news.tibiadata_adapter import TibiaDataError


def test_cache_hit_repairs_legacy_empty_boosted_document(tmp_path) -> None:
    """A valid cache hit replaces an old empty items document before publish."""
    cached_payload = {
        "updated_at": "2026-11-28T13:16:23Z",
        "creature": {
            "name": "Lamassu",
            "race": "lamassu",
            "image_url": "https://static.tibia.com/lamassu.gif",
        },
        "boss": {
            "name": "Dragon Pack",
            "image_url": "https://static.tibia.com/dragon-pack.gif",
        },
    }
    write_json(
        tmp_path / "boosted.json",
        {"updated_at": "", "items": []},
    )
    cache = FileCache(tmp_path / "cache")
    cache.set("boosted_snapshot", cached_payload)

    class UnusedAdapter:
        def fetch_boosted_creature(self):
            raise AssertionError("fresh cache should avoid an upstream request")

        def fetch_boosted_boss(self):
            raise AssertionError("fresh cache should avoid an upstream request")

    payload, cache_hit = publish_boosted_update(tmp_path, cache, UnusedAdapter())

    assert cache_hit is True
    assert payload == cached_payload
    assert validate_boosted_file(tmp_path) == cached_payload


@pytest.mark.parametrize(
    ("payload", "message"),
    [
        ({"updated_at": "", "items": []}, "obsolete items list"),
        (
            {
                "updated_at": "2026-11-28T13:16:23Z",
                "boss": {"name": "Dragon Pack", "image_url": ""},
            },
            "missing the boosted creature",
        ),
        (
            {
                "updated_at": "2026-11-28T13:16:23Z",
                "creature": {
                    "name": "Lamassu",
                    "race": "lamassu",
                    "image_url": "",
                },
            },
            "missing the boosted boss",
        ),
    ],
)
def test_workflow_validation_rejects_empty_or_missing_boosted_data(
    tmp_path,
    payload: dict[str, object],
    message: str,
) -> None:
    """The published-file check fails for empty lists or either missing record."""
    write_json(tmp_path / "boosted.json", payload)

    with pytest.raises(TibiaDataError, match=message):
        validate_boosted_file(tmp_path)
