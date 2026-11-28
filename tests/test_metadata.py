"""Tests for API metadata generation."""

from scripts.common.filesystem import read_json
from scripts.common.metadata import update_metadata, validate_metadata


def test_metadata_initializes_modules_and_updates_timestamp(tmp_path) -> None:
    """Metadata has the v1 shape and records the updated module timestamp."""
    stamp = "2026-11-28T12:00:00Z"

    result = update_metadata(tmp_path, "news", stamp)

    assert result["api_version"] == 1
    assert result["modules"] == {
        "news": stamp,
        "boosted": "",
        "rashid": "",
        "worlds": "",
        "events": "",
    }
    assert read_json(tmp_path / "metadata.json") == result


def test_metadata_preserves_other_module_timestamps(tmp_path) -> None:
    """Updating one module does not erase timestamps from other modules."""
    update_metadata(tmp_path, "news", "2026-11-28T12:00:00Z")

    result = update_metadata(tmp_path, "worlds", "2026-11-28T13:00:00Z")

    assert result["modules"]["news"] == "2026-11-28T12:00:00Z"
    assert result["modules"]["worlds"] == "2026-11-28T13:00:00Z"


def test_metadata_validator_requires_active_modules(tmp_path) -> None:
    """Metadata validation rejects active modules without generated data."""
    for module in ("news", "boosted", "rashid"):
        update_metadata(tmp_path, module, "2026-11-28T12:00:00Z")

    metadata = validate_metadata(tmp_path)

    assert metadata["modules"]["news"] == "2026-11-28T12:00:00Z"
    assert metadata["modules"]["boosted"] == "2026-11-28T12:00:00Z"
    assert metadata["modules"]["rashid"] == "2026-11-28T12:00:00Z"
