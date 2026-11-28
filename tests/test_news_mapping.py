"""Tests for domain mapping and new-versus-existing News behavior."""

from scripts.news.models import NewsItem
from scripts.news.update import build_news_payload, refresh_news


class FakeAdapter:
    """Adapter double returning domain records and tracking detail requests."""

    def __init__(self) -> None:
        self.detail_calls: list[str] = []

    def fetch_news_list(self) -> list[NewsItem]:
        """Return a summary of one known and one new item."""
        return [
            NewsItem(
                id="1",
                title="Updated list title",
                category="news",
                date="2026-11-28",
                thumbnail="",
                url="https://tibia.com/news/1",
                content="",
            ),
            NewsItem(
                id="2",
                title="New title",
                category="community",
                date="2026-11-28",
                thumbnail="",
                url="https://tibia.com/news/2",
                content="",
            ),
        ]

    def fetch_news_detail(self, news_id: str) -> NewsItem:
        """Record detail access and return the mapped detail model."""
        self.detail_calls.append(news_id)
        return NewsItem(
            id=news_id,
            title="New title from details",
            category="community",
            date="2026-11-28",
            thumbnail="",
            url="",
            content="<p>New article</p>",
        )


def test_refresh_fetches_details_only_for_new_ids_and_preserves_history() -> None:
    """Cached details are reused and old items remain in the API output."""
    adapter = FakeAdapter()
    existing = {
        "1": NewsItem(
            id="1",
            title="Old title",
            category="news",
            date="2026-11-27",
            thumbnail="",
            url="https://tibia.com/news/1",
            content="<p>Cached body</p>",
        ),
        "old": NewsItem(
            id="old",
            title="Older record",
            category="community",
            date="2026-09-01",
            thumbnail="",
            url="https://tibia.com/news/old",
            content="<p>Old body</p>",
        ),
    }

    result = refresh_news(adapter, existing)

    assert adapter.detail_calls == ["2"]
    assert result.new_count == 1
    assert result.skipped_count == 1
    assert [item.id for item in result.items] == ["1", "old", "2"]
    assert result.items[0].content == "<p>Cached body</p>"
    assert result.items[2].content == "<p>New article</p>"


def test_flutter_payload_keeps_existing_json_contract() -> None:
    """The serialized payload keys stay compatible with the current Flutter API."""
    item = NewsItem("1", "Title", "news", "2026-11-28", "", "url", "body")

    payload = build_news_payload([item], "2026-11-28T10:00:00Z")

    assert set(payload) == {"updated_at", "count", "items"}
    assert payload["items"][0] == {
        "id": "1",
        "title": "Title",
        "category": "news",
        "date": "2026-11-28",
        "thumbnail": "",
        "url": "url",
        "content": "body",
    }
