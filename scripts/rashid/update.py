"""Update Rashid's current city using Tibia's daily rotation schedule."""

from __future__ import annotations

import sys
from datetime import UTC, datetime, time, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
API_DIRECTORY = REPOSITORY_ROOT / "docs" / "api" / "v1"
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


def rashid_city_at(now: datetime) -> str:
    """Return Rashid's town for a timezone-aware instant."""
    if now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("Rashid schedule requires a timezone-aware datetime")
    local_now = now.astimezone(TIBIA_TIMEZONE)
    schedule_date = local_now.date()
    if local_now.timetz().replace(tzinfo=None) < SERVER_SAVE:
        schedule_date -= timedelta(days=1)
    return RASHID_CITIES[schedule_date.weekday()]


def build_rashid_payload(updated_at: str, now: datetime) -> dict[str, str]:
    """Build the public Rashid v1 document."""
    return {
        "updated_at": updated_at,
        "name": "Rashid",
        "city": rashid_city_at(now),
    }


def publish_rashid_update(
    api_directory: Path,
    *,
    now: datetime | None = None,
) -> dict[str, str]:
    """Generate Rashid's current location and update API metadata."""
    from scripts.common.filesystem import write_json
    from scripts.common.metadata import update_metadata
    from scripts.common.utils import utc_now_iso

    current_time = now or datetime.now(UTC)
    payload = build_rashid_payload(utc_now_iso(), current_time)
    write_json(api_directory / "rashid.json", payload)
    update_metadata(api_directory, "rashid", payload["updated_at"])
    return payload


def main() -> None:
    """Run the Rashid update."""
    if str(REPOSITORY_ROOT) not in sys.path:
        sys.path.insert(0, str(REPOSITORY_ROOT))

    from loguru import logger

    from scripts.common.logger import configure_logger

    configure_logger(REPOSITORY_ROOT / "logs")
    logger.info("Updating Rashid city using the Europe/Berlin 10:00 server save")
    payload = publish_rashid_update(API_DIRECTORY)
    logger.info("Published Rashid in {}", payload["city"])


if __name__ == "__main__":
    main()
