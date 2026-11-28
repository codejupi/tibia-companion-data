"""Update the boosted creature and boss JSON from TibiaData v5."""

from __future__ import annotations

import sys
from datetime import timedelta
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from scripts.common.cache import FileCache
    from scripts.news.tibiadata_adapter import TibiaDataAdapter

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
API_DIRECTORY = REPOSITORY_ROOT / "docs" / "api" / "v1"
CACHE_KEY = "boosted_snapshot"
CACHE_TTL = timedelta(minutes=20)


def build_boosted_payload(
    creature: dict[str, str],
    boss: dict[str, str],
    updated_at: str,
) -> dict[str, object]:
    """Build the public Boosted v1 document."""
    return {
        "updated_at": updated_at,
        "creature": creature,
        "boss": boss,
    }


def _is_valid_cached_payload(value: Any) -> bool:
    """Check that a cached snapshot has the public Boosted payload shape."""
    if (
        not isinstance(value, dict)
        or not isinstance(value.get("updated_at"), str)
        or not value["updated_at"]
    ):
        return False
    creature = value.get("creature")
    boss = value.get("boss")
    return (
        isinstance(creature, dict)
        and isinstance(creature.get("name"), str)
        and bool(creature["name"])
        and isinstance(creature.get("race"), str)
        and bool(creature["race"])
        and isinstance(creature.get("image_url"), str)
        and isinstance(boss, dict)
        and isinstance(boss.get("name"), str)
        and bool(boss["name"])
        and isinstance(boss.get("image_url"), str)
    )


def publish_boosted_update(
    api_directory: Path,
    cache: FileCache,
    adapter: TibiaDataAdapter,
) -> tuple[dict[str, object], bool]:
    """Publish Boosted data, reusing a fresh cached API snapshot when available."""
    from scripts.common.filesystem import write_json
    from scripts.common.metadata import update_metadata
    from scripts.common.utils import utc_now_iso

    cached = cache.get(CACHE_KEY, ttl=CACHE_TTL)
    if _is_valid_cached_payload(cached):
        return cached, True
    if cached is not None:
        cache.clear(CACHE_KEY)

    creature = adapter.fetch_boosted_creature()
    boss = adapter.fetch_boosted_boss()
    updated_at = utc_now_iso()
    payload = build_boosted_payload(creature, boss, updated_at)
    write_json(api_directory / "boosted.json", payload)
    update_metadata(api_directory, "boosted", updated_at)
    cache.set(CACHE_KEY, payload)
    return payload, False


def main() -> None:
    """Run the Boosted update and preserve published data on upstream errors."""
    if str(REPOSITORY_ROOT) not in sys.path:
        sys.path.insert(0, str(REPOSITORY_ROOT))

    from loguru import logger

    from scripts.common.cache import FileCache
    from scripts.common.logger import configure_logger
    from scripts.news.tibiadata_adapter import TibiaDataAdapter

    configure_logger(REPOSITORY_ROOT / "logs")
    try:
        logger.info("Starting Boosted update from TibiaData v5")
        payload, cache_hit = publish_boosted_update(
            API_DIRECTORY,
            FileCache(REPOSITORY_ROOT / "cache"),
            TibiaDataAdapter(),
        )
        if cache_hit:
            logger.info("Using a fresh Boosted snapshot from cache")
        else:
            logger.info("Published boosted creature: {}", payload["creature"]["name"])
            logger.info("Published boosted boss: {}", payload["boss"]["name"])
    except Exception:
        logger.exception("Boosted update failed; previous API files were preserved")
        raise


if __name__ == "__main__":
    main()
