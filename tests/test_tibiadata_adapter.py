"""Tests for TibiaData v5 transport and domain mapping."""

from typing import Any

import pytest
import requests

from scripts.news.tibiadata_adapter import TibiaDataAdapter, TibiaDataError


class FakeResponse:
    """Small requests.Response substitute for deterministic adapter tests."""

    def __init__(self, payload: Any, status_code: int = 200) -> None:
        self.payload = payload
        self.status_code = status_code

    def json(self) -> Any:
        """Return payload or simulate malformed JSON."""
        if isinstance(self.payload, Exception):
            raise self.payload
        return self.payload

    def raise_for_status(self) -> None:
        """Raise the standard requests error for failed status codes."""
        if self.status_code >= 400:
            raise requests.HTTPError(f"HTTP {self.status_code}")


class FakeSession:
    """Return queued API responses and record the requested URL order."""

    def __init__(self, responses: list[FakeResponse | Exception]) -> None:
        self.responses = list(responses)
        self.urls: list[str] = []

    def get(self, url: str, timeout: Any) -> FakeResponse:
        """Return the next queued response or raise its queued exception."""
        self.urls.append(url)
        response = self.responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return response


def test_fetch_list_maps_upstream_records_to_domain_model() -> None:
    """List records become domain items with the Flutter field names."""
    session = FakeSession([FakeResponse({"news": [{
        "id": 9001,
        "date": "2026-11-28",
        "news": "Test headline",
        "category": "development",
        "type": "news",
        "url": "https://www.tibia.com/news/?id=9001",
        "url_api": "https://api.tibiadata.com/v5/news/id/9001",
    }]})])
    adapter = TibiaDataAdapter(session=session)

    result = adapter.fetch_news_list()

    assert result[0].to_dict() == {
        "id": "9001",
        "title": "Test headline",
        "category": "development",
        "date": "2026-11-28",
        "thumbnail": "",
        "url": "https://www.tibia.com/news/?id=9001",
        "content": "",
    }
    assert session.urls == ["https://api.tibiadata.com/v5/news/latest"]


def test_fetch_detail_maps_html_content_and_domain_fields() -> None:
    """Detail data maps content_html without exposing the upstream response."""
    session = FakeSession([FakeResponse({"news": {
        "id": 9001,
        "date": "2026-11-28",
        "category": "development",
        "type": "news",
        "title": "Test headline",
        "url": "https://www.tibia.com/news/?id=9001",
        "content": "plain text",
        "content_html": "<p>Article</p>",
    }})])
    adapter = TibiaDataAdapter(session=session)

    item = adapter.fetch_news_detail("9001")

    assert item.id == "9001"
    assert item.title == "Test headline"
    assert item.content == "<p>Article</p>"
    assert set(item.to_dict()) == {
        "id", "title", "category", "date", "thumbnail", "url", "content"
    }


def test_fetches_boosted_creature_from_v5_creatures() -> None:
    """The v5 boosted creature name, race, and image are mapped."""
    session = FakeSession([FakeResponse({"creatures": {"boosted": {
        "name": "Lamassu",
        "race": "lamassu",
        "image_url": "https://static.tibia.com/lamassu.gif",
        "featured": True,
    }}})])
    adapter = TibiaDataAdapter(session=session)

    assert adapter.fetch_boosted_creature() == {
        "name": "Lamassu",
        "race": "lamassu",
        "image_url": "https://static.tibia.com/lamassu.gif",
    }
    assert session.urls == ["https://api.tibiadata.com/v5/creatures"]


def test_fetches_boosted_boss_from_v5_boostable_bosses() -> None:
    """The v5 boosted boss name and optional image are mapped."""
    session = FakeSession([FakeResponse({"boostable_bosses": {"boosted": {
        "name": "Dragon Pack",
        "image_url": "https://static.tibia.com/dragon-pack.gif",
        "featured": True,
    }}})])
    adapter = TibiaDataAdapter(session=session)

    assert adapter.fetch_boosted_boss() == {
        "name": "Dragon Pack",
        "image_url": "https://static.tibia.com/dragon-pack.gif",
    }
    assert session.urls == ["https://api.tibiadata.com/v5/boostablebosses"]


@pytest.mark.parametrize(
    ("payload", "method", "message"),
    [
        (
            {"creatures": {"boosted": {}}},
            "fetch_boosted_creature",
            "creatures.boosted.name",
        ),
        (
            {"boostable_bosses": {"boosted": {}}},
            "fetch_boosted_boss",
            "boostable_bosses.boosted.name",
        ),
    ],
)
def test_invalid_boosted_record_is_reported(
    payload: dict[str, Any],
    method: str,
    message: str,
) -> None:
    """A malformed boosted record is an explicit upstream error."""
    adapter = TibiaDataAdapter(session=FakeSession([FakeResponse(payload)]))

    with pytest.raises(TibiaDataError, match=message):
        getattr(adapter, method)()


@pytest.mark.parametrize(
    ("status", "message"),
    [(404, "404"), (429, "rate limit"), (500, "server error")],
)
def test_http_errors_are_reported(status: int, message: str) -> None:
    """Missing, rate-limited, and failed upstream requests are explicit errors."""
    adapter = TibiaDataAdapter(session=FakeSession([FakeResponse({}, status)]))

    with pytest.raises(TibiaDataError, match=message):
        adapter.fetch_news_list()


def test_invalid_json_is_reported() -> None:
    """A malformed response body becomes an adapter error."""
    response = FakeResponse(requests.exceptions.JSONDecodeError("bad", "{", 1))
    adapter = TibiaDataAdapter(session=FakeSession([response]))

    with pytest.raises(TibiaDataError, match="invalid JSON"):
        adapter.fetch_news_list()


def test_network_timeout_is_reported() -> None:
    """Connection failures and timeouts are surfaced without returning data."""
    adapter = TibiaDataAdapter(session=FakeSession([requests.Timeout("timeout")]))

    with pytest.raises(TibiaDataError, match="timed out"):
        adapter.fetch_news_list()


def test_invalid_api_shape_is_reported() -> None:
    """A successful HTTP response still fails when the News schema is invalid."""
    adapter = TibiaDataAdapter(session=FakeSession([FakeResponse({"news": {}})]))

    with pytest.raises(TibiaDataError, match="news array"):
        adapter.fetch_news_list()
