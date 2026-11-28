"""Generate all API documents for one GitHub Pages build."""

from __future__ import annotations

import sys
from datetime import datetime
from pathlib import Path
from typing import Any

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
API_DIRECTORY = REPOSITORY_ROOT / "api" / "v1"
CACHE_DIRECTORY = REPOSITORY_ROOT / "cache"


def generate_all(
    api_directory: Path,
    cache_directory: Path,
    *,
    adapter: Any = None,
    now: datetime | None = None,
    logger: Any = None,
) -> dict[str, dict[str, object]]:
    """Run each generator and validate every required API document."""
    from scripts.boosted.update import update as update_boosted
    from scripts.common.cache import FileCache
    from scripts.news.tibiadata_adapter import TibiaDataAdapter
    from scripts.news.update import update as update_news
    from scripts.rashid.update import update as update_rashid
    from scripts.validate import validate_all

    cache = FileCache(cache_directory)
    upstream = TibiaDataAdapter() if adapter is None else adapter
    update_news(api_directory, cache, upstream, logger)
    update_boosted(api_directory, cache, upstream)
    update_rashid(api_directory, cache, now=now)
    return validate_all(api_directory)


def main() -> None:
    """Run the full generation pipeline from the repository root."""
    if str(REPOSITORY_ROOT) not in sys.path:
        sys.path.insert(0, str(REPOSITORY_ROOT))

    from loguru import logger

    from scripts.common.logger import configure_logger
    from scripts.news.tibiadata_adapter import TibiaDataAdapter

    configure_logger(REPOSITORY_ROOT / "logs")
    logger.info("Generating API documents from TibiaData v5 and the Rashid schedule")
    documents = generate_all(
        API_DIRECTORY,
        CACHE_DIRECTORY,
        adapter=TibiaDataAdapter(),
        logger=logger,
    )
    logger.info("Generated and validated API modules: {}", ", ".join(documents))


if __name__ == "__main__":
    main()
