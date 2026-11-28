"""Update the Flutter-facing News JSON from TibiaData v5."""

from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path
from time import monotonic
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from scripts.common.cache import FileCache
    from scripts.news.models import NewsItem
    from scripts.news.tibiadata_adapter import TibiaDataAdapter

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
API_DIRECTORY = REPOSITORY_ROOT / "docs" / "api" / "v1"


@dataclass(frozen=True, slots=True)
class NewsUpdateResult:
    """Updated domain items and refresh metrics."""

    items: list[NewsItem]
    new_count: int
    skipped_count: int
    list_seconds: float
    detail_seconds: float


def build_news_payload(
    items: list[NewsItem],
    updated_at: str,
) -> dict[str, object]:
    """Build the unchanged Flutter-facing News v1 document."""
    serialized_items = [item.to_dict() for item in items]
    return {
        "updated_at": updated_at,
        "count": len(serialized_items),
        "items": serialized_items,
    }


def refresh_news(
    adapter: TibiaDataAdapter,
    existing: dict[str, NewsItem],
) -> NewsUpdateResult:
    """Fetch the list and retrieve details only for IDs not already stored."""
    started = monotonic()
    summaries = adapter.fetch_news_list()
    list_seconds = monotonic() - started
    detail_started = monotonic()
    items_by_id = dict(existing)
    new_count = 0
    skipped_count = 0

    for summary in summaries:
        previous = items_by_id.get(summary.id)
        if previous is not None:
            items_by_id[summary.id] = summary.keep_content_from(previous)
            skipped_count += 1
            continue
        detail = adapter.fetch_news_detail(summary.id)
        items_by_id[summary.id] = summary.merge_detail(detail)
        new_count += 1

    return NewsUpdateResult(
        items=list(items_by_id.values()),
        new_count=new_count,
        skipped_count=skipped_count,
        list_seconds=list_seconds,
        detail_seconds=monotonic() - detail_started,
    )


def publish_news_update(
    api_directory: Path,
    cache: FileCache,
    adapter: TibiaDataAdapter,
    existing: dict[str, NewsItem],
) -> tuple[NewsUpdateResult, dict[str, object], float]:
    """Fetch, generate, and publish News only after all API calls succeed."""
    from scripts.common.filesystem import write_json
    from scripts.common.metadata import update_metadata
    from scripts.common.utils import utc_now_iso

    result = refresh_news(adapter, existing)
    generation_started = monotonic()
    updated_at = utc_now_iso()
    payload = build_news_payload(result.items, updated_at)
    write_json(api_directory / "news.json", payload)
    cache.set(
        "news_items",
        {item.id: item.to_dict() for item in result.items},
    )
    update_metadata(api_directory, "news", updated_at)
    return result, payload, monotonic() - generation_started


def _load_existing_items(cache: FileCache, logger: Any) -> dict[str, NewsItem]:
    """Load previously published and cached domain items without losing history."""
    from scripts.common.filesystem import read_json
    from scripts.news.models import NewsItem

    existing: dict[str, NewsItem] = {}
    cache_value = None
    try:
        cache_value = cache.get("news_items")
    except (OSError, ValueError, TypeError):
        logger.warning("News cache is unreadable; falling back to published JSON")

    if isinstance(cache_value, dict):
        for raw_item in cache_value.values():
            if isinstance(raw_item, dict):
                try:
                    item = NewsItem.from_dict(raw_item)
                except ValueError:
                    logger.warning("Ignoring malformed item in News cache")
                else:
                    existing[item.id] = item

    published_path = API_DIRECTORY / "news.json"
    if published_path.is_file():
        published = read_json(published_path)
        raw_items = published.get("items") if isinstance(published, dict) else None
        if not isinstance(raw_items, list):
            raise ValueError("Published news.json has an invalid items field")
        for raw_item in raw_items:
            if not isinstance(raw_item, dict):
                raise ValueError("Published news.json contains a malformed item")
            item = NewsItem.from_dict(raw_item)
            existing[item.id] = item
    return existing


def main() -> None:
    """Run the News update and publish only after every API call succeeds."""
    if str(REPOSITORY_ROOT) not in sys.path:
        sys.path.insert(0, str(REPOSITORY_ROOT))

    from loguru import logger

    from scripts.common.cache import FileCache
    from scripts.common.logger import configure_logger
    from scripts.news.models import NewsItem
    from scripts.news.tibiadata_adapter import TibiaDataAdapter

    configure_logger(REPOSITORY_ROOT / "logs")
    started = monotonic()
    errors = 0
    cache = FileCache(REPOSITORY_ROOT / "cache")
    try:
        logger.info("Starting News update from TibiaData v5")
        existing = _load_existing_items(cache, logger)
        result, payload, generation_seconds = publish_news_update(
            API_DIRECTORY,
            cache,
            TibiaDataAdapter(),
            existing,
        )

        logger.info("News list download: {:.2f}s", result.list_seconds)
        logger.info("News details download: {:.2f}s", result.detail_seconds)
        logger.info("New news: {}", result.new_count)
        logger.info("Skipped existing news: {}", result.skipped_count)
        logger.info("JSON generation: {:.2f}s", generation_seconds)
        logger.info("Published news count: {}", payload["count"])
    except Exception:
        errors += 1
        logger.exception("News update failed; previous API files were preserved")
        raise
    finally:
        logger.info("Errors: {}", errors)
        logger.info("Finished News update in {:.2f}s", monotonic() - started)


if __name__ == "__main__":
    main()
