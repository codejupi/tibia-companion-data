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
API_DIRECTORY = REPOSITORY_ROOT / "api" / "v1"
CACHE_KEY = "boosted_snapshot"
CACHE_TTL = timedelta(minutes=20)


def build_boosted_payload(
    creature: dict[str, str],
    boss: dict[str, str],
    updated_at: str,
) -> dict[str, object]:
    """Build the public Boosted v1 document."""
    payload: dict[str, object] = {
        "updated_at": updated_at,
        "creature": creature,
        "boss": boss,
    }
    return validate_boosted_payload(payload)


def validate_boosted_payload(value: Any) -> dict[str, object]:
    """Reject legacy or incomplete Boosted documents before publishing them."""
    from scripts.news.tibiadata_adapter import TibiaDataError

    if not isinstance(value, dict):
        raise TibiaDataError("Boosted JSON must be an object")
    if "items" in value:
        raise TibiaDataError("Boosted JSON contains the obsolete items list")
    if (
        not isinstance(value.get("updated_at"), str)
        or not value["updated_at"].strip()
    ):
        raise TibiaDataError("Boosted JSON has no update timestamp")

    creature = value.get("creature")
    if not isinstance(creature, dict):
        raise TibiaDataError("Boosted JSON is missing the boosted creature")
    if (
        not isinstance(creature.get("name"), str)
        or not creature["name"].strip()
        or not isinstance(creature.get("race"), str)
        or not creature["race"].strip()
        or not isinstance(creature.get("image_url"), str)
    ):
        raise TibiaDataError("Boosted JSON has an invalid boosted creature")

    boss = value.get("boss")
    if not isinstance(boss, dict):
        raise TibiaDataError("Boosted JSON is missing the boosted boss")
    if (
        not isinstance(boss.get("name"), str)
        or not boss["name"].strip()
        or not isinstance(boss.get("image_url"), str)
    ):
        raise TibiaDataError("Boosted JSON has an invalid boosted boss")
    return value


def validate(api_directory: Path) -> dict[str, object]:
    """Read and validate the generated Boosted document."""
    from scripts.common.filesystem import read_json

    return validate_boosted_payload(read_json(api_directory / "boosted.json"))


def validate_boosted_file(api_directory: Path) -> dict[str, object]:
    """Compatibility alias for callers validating the public Boosted file."""
    return validate(api_directory)


def _is_valid_cached_payload(value: Any) -> bool:
    """Check that a cached snapshot has the public Boosted payload shape."""
    from scripts.news.tibiadata_adapter import TibiaDataError

    try:
        validate_boosted_payload(value)
    except TibiaDataError:
        return False
    return True


def publish_boosted_update(
    api_directory: Path,
    cache: FileCache,
    adapter: TibiaDataAdapter,
) -> tuple[dict[str, object], bool]:
    """Publish Boosted data, reusing a fresh cached API snapshot when available."""
    from scripts.common.filesystem import write_json
    from scripts.common.metadata import update_metadata
    from scripts.common.utils import utc_now_iso
    from scripts.news.tibiadata_adapter import TibiaDataError

    cached = cache.get(CACHE_KEY, ttl=CACHE_TTL)
    if _is_valid_cached_payload(cached):
        payload = cached
        cache_hit = True
    else:
        if cached is not None:
            cache.clear(CACHE_KEY)
        creature = adapter.fetch_boosted_creature()
        boss = adapter.fetch_boosted_boss()
        payload = build_boosted_payload(
            creature,
            boss,
            utc_now_iso(),
        )
        cache_hit = False

    write_json(api_directory / "boosted.json", payload)
    published_payload = validate_boosted_file(api_directory)
    updated_at = published_payload["updated_at"]
    if not isinstance(updated_at, str):
        raise TibiaDataError("Boosted JSON has an invalid update timestamp")
    update_metadata(api_directory, "boosted", updated_at)
    if not cache_hit:
        cache.set(CACHE_KEY, published_payload)
    return published_payload, cache_hit


def update(
    api_directory: Path,
    cache: FileCache,
    adapter: TibiaDataAdapter,
) -> tuple[dict[str, object], bool]:
    """Generate the Boosted document and validate it before returning."""
    return publish_boosted_update(api_directory, cache, adapter)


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
        logger.exception("Boosted update failed")
        raise


if __name__ == "__main__":
    main()
