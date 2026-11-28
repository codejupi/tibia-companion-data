"""Tests for News document validation."""

import pytest

from scripts.news.update import validate_news_payload


def test_news_validator_rejects_empty_items() -> None:
    """A successful workflow cannot publish an empty News response."""
    with pytest.raises(ValueError, match="no items"):
        validate_news_payload({
            "updated_at": "2026-11-28T12:00:00Z",
            "count": 0,
            "items": [],
        })


def test_news_validator_rejects_count_mismatch() -> None:
    """The count field must match the generated item array."""
    with pytest.raises(ValueError, match="count"):
        validate_news_payload({
            "updated_at": "2026-11-28T12:00:00Z",
            "count": 2,
            "items": [{
                "id": "1",
                "title": "Headline",
                "category": "news",
                "date": "2026-11-28",
                "thumbnail": "",
                "url": "",
                "content": "",
            }],
        })
