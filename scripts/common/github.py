"""Helpers for detecting GitHub Actions runtime context."""

import os


def is_github_actions() -> bool:
    """Return whether this process is running in GitHub Actions."""
    return os.getenv("GITHUB_ACTIONS", "").lower() == "true"


def repository_name() -> str | None:
    """Return the Actions repository name when available."""
    return os.getenv("GITHUB_REPOSITORY")
