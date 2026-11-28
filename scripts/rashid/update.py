"""Update Rashid's current city using Tibia's daily rotation schedule."""

from __future__ import annotations

import sys
from datetime import UTC, date, datetime, time, timedelta
from pathlib import Path
from typing import TYPE_CHECKING, Any
from zoneinfo import ZoneInfo

if TYPE_CHECKING:
    from scripts.common.cache import FileCache

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
API_DIRECTORY = REPOSITORY_ROOT / "api" / "v1"
TIBIA_TIMEZONE = ZoneInfo("Europe/Berlin")
SERVER_SAVE = time(10, 0)
RASHID_CITIES = (
    "Svargrond",
    "Liberty Bay",
    "Port Hope",
    "Ankrahmun",
    "Darashia",
    "Edron",
    "Carlin",
)


def rashid_schedule_date(now: datetime) -> date:
    """Return the local Tibia schedule date for a timezone-aware instant."""
    if now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("Rashid schedule requires a timezone-aware datetime")
    local_now = now.astimezone(TIBIA_TIMEZONE)
    schedule_date = local_now.date()
    if local_now.timetz().replace(tzinfo=None) < SERVER_SAVE:
        schedule_date -= timedelta(days=1)
    return schedule_date


def rashid_city_at(now: datetime) -> str:
    """Return Rashid's town for a timezone-aware instant."""
    return RASHID_CITIES[rashid_schedule_date(now).weekday()]


def build_rashid_payload(updated_at: str, now: datetime) -> dict[str, str]:
    """Build the public Rashid v1 document."""
    return {
        "updated_at": updated_at,
        "name": "Rashid",
        "city": rashid_city_at(now),
    }


def validate_rashid_payload(value: Any) -> dict[str, str]:
    """Validate the Rashid v1 document and reject missing values."""
    if not isinstance(value, dict):
        raise ValueError("Rashid JSON must be an object")
    if not isinstance(value.get("updated_at"), str) or not value["updated_at"].strip():
        raise ValueError("Rashid JSON has no update timestamp")
    if value.get("name") != "Rashid":
        raise ValueError("Rashid JSON has an invalid NPC name")
    if value.get("city") not in RASHID_CITIES:
        raise ValueError("Rashid JSON has an invalid city")
    return value


def validate(api_directory: Path) -> dict[str, str]:
    """Read and validate the generated Rashid document."""
    from scripts.common.filesystem import read_json

    return validate_rashid_payload(read_json(api_directory / "rashid.json"))


def _publish_payload(
    api_directory: Path,
    payload: dict[str, str],
) -> dict[str, str]:
    from scripts.common.filesystem import write_json
    from scripts.common.metadata import update_metadata

    validate_rashid_payload(payload)
    write_json(api_directory / "rashid.json", payload)
    published_payload = validate(api_directory)
    update_metadata(
        api_directory,
        "rashid",
        published_payload["updated_at"],
    )
    return published_payload


def publish_rashid_update(
    api_directory: Path,
    *,
    now: datetime | None = None,
) -> dict[str, str]:
    """Generate Rashid's current location and update API metadata."""
    from scripts.common.utils import utc_now_iso

    current_time = now or datetime.now(UTC)
    payload = build_rashid_payload(utc_now_iso(), current_time)
    return _publish_payload(api_directory, payload)


def update(
    api_directory: Path,
    cache: FileCache,
    *,
    now: datetime | None = None,
) -> dict[str, str]:
    """Generate Rashid data, using a schedule-date-specific cache entry."""
    from scripts.common.utils import utc_now_iso

    current_time = now or datetime.now(UTC)
    schedule_date = rashid_schedule_date(current_time)
    cache_key = f"rashid_{schedule_date.isoformat()}"
    expected_city = RASHID_CITIES[schedule_date.weekday()]
    cached: Any = cache.get(cache_key)
    if isinstance(cached, dict) and cached.get("city") == expected_city:
        city = expected_city
    else:
        if cached is not None:
            cache.clear(cache_key)
        city = expected_city
        cache.set(cache_key, {"city": city})

    payload = validate_rashid_payload({
        "updated_at": utc_now_iso(),
        "name": "Rashid",
        "city": city,
    })
    return _publish_payload(api_directory, payload)


def main() -> None:
    """Run the Rashid update."""
    if str(REPOSITORY_ROOT) not in sys.path:
        sys.path.insert(0, str(REPOSITORY_ROOT))

    from loguru import logger

    from scripts.common.cache import FileCache
    from scripts.common.logger import configure_logger

    configure_logger(REPOSITORY_ROOT / "logs")
    logger.info("Updating Rashid city using the Europe/Berlin 10:00 server save")
    payload = update(
        API_DIRECTORY,
        FileCache(REPOSITORY_ROOT / "cache" / "rashid"),
    )
    logger.info("Published Rashid in {}", payload["city"])


if __name__ == "__main__":
    main()
