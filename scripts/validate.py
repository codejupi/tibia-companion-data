"""Validate all generated public API documents."""

from __future__ import annotations

import sys
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
API_DIRECTORY = REPOSITORY_ROOT / "api" / "v1"


def validate_all(api_directory: Path) -> dict[str, dict[str, object]]:
    """Validate the required News, Boosted, and Rashid documents."""
    from scripts.boosted.update import validate as validate_boosted
    from scripts.common.metadata import validate_metadata
    from scripts.news.update import validate as validate_news
    from scripts.rashid.update import validate as validate_rashid

    documents = {
        "news": validate_news(api_directory),
        "boosted": validate_boosted(api_directory),
        "rashid": validate_rashid(api_directory),
        "metadata": validate_metadata(api_directory),
    }
    return documents


def main() -> None:
    """Validate generated files and report each module."""
    if str(REPOSITORY_ROOT) not in sys.path:
        sys.path.insert(0, str(REPOSITORY_ROOT))

    documents = validate_all(API_DIRECTORY)
    for module in documents:
        print(f"Validated {module}.json")


if __name__ == "__main__":
    main()
