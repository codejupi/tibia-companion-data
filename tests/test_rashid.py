"""Tests for Rashid's server-save-based city rotation."""

from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from scripts.common.cache import FileCache
from scripts.rashid.update import rashid_city_at, update, validate_rashid_payload

BERLIN = ZoneInfo("Europe/Berlin")


@pytest.mark.parametrize(
    ("date", "city"),
    [
        ("2026-11-30", "Svargrond"),
        ("2026-12-01", "Liberty Bay"),
        ("2026-12-02", "Port Hope"),
        ("2026-12-03", "Ankrahmun"),
        ("2026-12-04", "Darashia"),
        ("2026-12-05", "Edron"),
        ("2026-12-06", "Carlin"),
    ],
)
def test_rashid_city_follows_weekday_rotation(date: str, city: str) -> None:
    """The town schedule follows Monday through Sunday in Tibia order."""
    assert rashid_city_at(datetime.fromisoformat(f"{date}T10:00:00").replace(
        tzinfo=BERLIN
    )) == city


def test_rashid_city_changes_at_1000_berlin_server_save() -> None:
    """Before server save Rashid is still in the previous day's city."""
    before_save = datetime(2026, 11, 30, 9, 59, tzinfo=BERLIN)
    after_save = datetime(2026, 11, 30, 10, 0, tzinfo=BERLIN)

    assert rashid_city_at(before_save) == "Carlin"
    assert rashid_city_at(after_save) == "Svargrond"


def test_rashid_schedule_rejects_naive_datetime() -> None:
    """A naive instant cannot silently use the machine's local timezone."""
    with pytest.raises(ValueError, match="timezone-aware"):
        rashid_city_at(datetime(2026, 11, 30, 10, 0))


def test_rashid_update_uses_shared_cache_and_validates_file(tmp_path) -> None:
    """Rashid generation creates its date cache and valid endpoint document."""
    now = datetime(2026, 11, 30, 10, 0, tzinfo=BERLIN)
    cache = FileCache(tmp_path / "cache")

    payload = update(tmp_path, cache, now=now)

    assert payload["city"] == "Svargrond"
    assert validate_rashid_payload(payload) == payload
    assert cache.get("rashid_2026-11-30") == {"city": "Svargrond"}
