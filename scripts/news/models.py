"""Domain models used by the News module."""

from dataclasses import asdict, dataclass
from typing import Any


@dataclass(frozen=True, slots=True)
class NewsItem:
    """A Tibia Companion news item independent of upstream API schemas."""

    id: str
    title: str
    category: str
    date: str
    thumbnail: str
    url: str
    content: str

    def to_dict(self) -> dict[str, str]:
        """Serialize to the stable Flutter-facing v1 item format."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "NewsItem":
        """Restore a domain item from the previously published API format."""
        item_id = str(data.get("id", ""))
        if not item_id:
            raise ValueError("Existing news item is missing its id")
        return cls(
            id=item_id,
            title=str(data.get("title", "")),
            category=str(data.get("category", "")),
            date=str(data.get("date", "")),
            thumbnail=str(data.get("thumbnail", "")),
            url=str(data.get("url", "")),
            content=str(data.get("content", "")),
        )

    def keep_content_from(self, existing: "NewsItem") -> "NewsItem":
        """Use fresh list metadata while preserving a previously fetched body."""
        return NewsItem(
            id=self.id,
            title=self.title or existing.title,
            category=self.category or existing.category,
            date=self.date or existing.date,
            thumbnail=self.thumbnail or existing.thumbnail,
            url=self.url or existing.url,
            content=existing.content,
        )

    def merge_detail(self, detail: "NewsItem") -> "NewsItem":
        """Combine listing metadata with one newly fetched article detail."""
        return NewsItem(
            id=self.id,
            title=detail.title or self.title,
            category=detail.category or self.category,
            date=detail.date or self.date,
            thumbnail=detail.thumbnail or self.thumbnail,
            url=detail.url or self.url,
            content=detail.content,
        )
