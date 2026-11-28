"""Assemble the static site artifact without changing tracked files."""

from __future__ import annotations

import shutil
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
API_DIRECTORY = REPOSITORY_ROOT / "api"
SITE_DIRECTORY = REPOSITORY_ROOT / "site"


def prepare_pages(
    api_directory: Path,
    site_directory: Path,
    nojekyll_file: Path,
) -> None:
    """Copy API files under the unchanged /api URL path for Pages."""
    shutil.copytree(
        api_directory,
        site_directory / "api",
        dirs_exist_ok=True,
    )
    shutil.copy2(nojekyll_file, site_directory / ".nojekyll")


def main() -> None:
    """Prepare the artifact consumed by actions/upload-pages-artifact."""
    prepare_pages(
        API_DIRECTORY,
        SITE_DIRECTORY,
        REPOSITORY_ROOT / ".nojekyll",
    )


if __name__ == "__main__":
    main()
