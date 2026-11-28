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
API_DIRECTORY = REPOSITORY_ROOT / "api" / "v1"


@dataclass(frozen=True, slots=True)
class NewsUpdateResult:
    """Updated domain items and refresh metrics."""

    items: list[NewsItem]
    new_count: int
    skipped_count: int
    list_seconds: float
    detail_seconds: float


def validate_news_payload(value: Any) -> dict[str, object]:
    """Validate the unchanged News v1 contract and reject empty documents."""
    if not isinstance(value, dict):
        raise ValueError("News JSON must be an object")
    if not isinstance(value.get("updated_at"), str) or not value["updated_at"].strip():
        raise ValueError("News JSON has no update timestamp")
    items = value.get("items")
    count = value.get("count")
    if not isinstance(items, list) or not items:
        raise ValueError("News JSON has no items")
    if type(count) is not int or count != len(items):
        raise ValueError("News JSON count does not match its items")

    required_fields = {
        "id", "title", "category", "date", "thumbnail", "url", "content"
    }
    for index, item in enumerate(items):
        if not isinstance(item, dict) or set(item) != required_fields:
            raise ValueError(f"News JSON item {index} has an invalid shape")
        if any(not isinstance(item[field], str) for field in required_fields):
            raise ValueError(f"News JSON item {index} has a non-string field")
        if not item["id"].strip() or not item["title"].strip():
            raise ValueError(f"News JSON item {index} is missing its id or title")
    return value


def validate(api_directory: Path) -> dict[str, object]:
    """Read and validate the generated News document."""
    from scripts.common.filesystem import read_json

    return validate_news_payload(read_json(api_directory / "news.json"))


def build_news_payload(
    items: list[NewsItem],
    updated_at: str,
) -> dict[str, object]:
    """Build the unchanged Flutter-facing News v1 document."""
    serialized_items = [item.to_dict() for item in items]
    return validate_news_payload({
        "updated_at": updated_at,
        "count": len(serialized_items),
        "items": serialized_items,
    })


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
    validate(api_directory)
    cache.set(
        "news_items",
        {item.id: item.to_dict() for item in result.items},
    )
    update_metadata(api_directory, "news", updated_at)
    return result, payload, monotonic() - generation_started


def _load_existing_items(
    api_directory: Path,
    cache: FileCache,
    logger: Any,
) -> dict[str, NewsItem]:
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

    published_path = api_directory / "news.json"
    if published_path.is_file():
        published = read_json(published_path)
        validate_news_payload(published)
        raw_items = published.get("items") if isinstance(published, dict) else None
        if not isinstance(raw_items, list):
            raise ValueError("Published news.json has an invalid items field")
        for raw_item in raw_items:
            if not isinstance(raw_item, dict):
                raise ValueError("Published news.json contains a malformed item")
            item = NewsItem.from_dict(raw_item)
            existing[item.id] = item
    return existing


def update(
    api_directory: Path,
    cache: FileCache,
    adapter: TibiaDataAdapter,
    logger: Any = None,
) -> tuple[NewsUpdateResult, dict[str, object], float]:
    """Load prior News history, generate the document, and validate it."""
    if logger is None:
        from loguru import logger as application_logger

        logger = application_logger
    existing = _load_existing_items(api_directory, cache, logger)
    return publish_news_update(api_directory, cache, adapter, existing)


def main() -> None:
    """Run the News update and publish only after every API call succeeds."""
    if str(REPOSITORY_ROOT) not in sys.path:
        sys.path.insert(0, str(REPOSITORY_ROOT))

    from loguru import logger

    from scripts.common.cache import FileCache
    from scripts.common.logger import configure_logger
    from scripts.news.tibiadata_adapter import TibiaDataAdapter

    configure_logger(REPOSITORY_ROOT / "logs")
    started = monotonic()
    errors = 0
    cache = FileCache(REPOSITORY_ROOT / "cache")
    try:
        logger.info("Starting News update from TibiaData v5")
        result, payload, generation_seconds = update(
            API_DIRECTORY,
            cache,
            TibiaDataAdapter(),
            logger,
        )

        logger.info("News list download: {:.2f}s", result.list_seconds)
        logger.info("News details download: {:.2f}s", result.detail_seconds)
        logger.info("New news: {}", result.new_count)
        logger.info("Skipped existing news: {}", result.skipped_count)
        logger.info("JSON generation: {:.2f}s", generation_seconds)
        logger.info("Published news count: {}", payload["count"])
    except Exception:
        errors += 1
        logger.exception("News update failed")
        raise
    finally:
        logger.info("Errors: {}", errors)
        logger.info("Finished News update in {:.2f}s", monotonic() - started)


if __name__ == "__main__":
    main()
