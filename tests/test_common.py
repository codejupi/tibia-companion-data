"""Tests for shared filesystem and utility behavior."""

from scripts.common.filesystem import read_json, write_json
from scripts.common.utils import utc_now_iso


def test_write_json_creates_parent_and_round_trips(tmp_path) -> None:
    """JSON helper creates directories and preserves payload data."""
    destination = tmp_path / "nested" / "sample.json"
    payload = {"items": [1, 2], "enabled": True}

    write_json(destination, payload)

    assert read_json(destination) == payload


def test_utc_now_iso_uses_utc_suffix() -> None:
    """Generated timestamps are explicitly marked as UTC."""
    assert utc_now_iso().endswith("Z")
