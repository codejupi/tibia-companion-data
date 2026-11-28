"""Integration tests for generating and staging all required API documents."""

from datetime import datetime, timezone

from scripts.generate import generate_all
from scripts.prepare_pages import prepare_pages
from scripts.validate import validate_all
from scripts.news.models import NewsItem


class FixtureAdapter:
    """Provide deterministic upstream values for a complete pipeline run."""

    def fetch_news_list(self) -> list[NewsItem]:
        return [
            NewsItem(
                "101",
                "Integration headline",
                "news",
                "2026-11-28",
                "",
                "https://www.tibia.com/news/?id=101",
                "",
            )
        ]

    def fetch_news_detail(self, news_id: str) -> NewsItem:
        return NewsItem(
            news_id,
            "Integration headline",
            "news",
            "2026-11-28",
            "",
            "https://www.tibia.com/news/?id=101",
            "<p>Integration body</p>",
        )

    def fetch_boosted_creature(self) -> dict[str, str]:
        return {
            "name": "Lamassu",
            "race": "lamassu",
            "image_url": "https://static.tibia.com/lamassu.gif",
        }

    def fetch_boosted_boss(self) -> dict[str, str]:
        return {
            "name": "Dragon Pack",
            "image_url": "https://static.tibia.com/dragon-pack.gif",
        }


def test_full_generation_creates_and_validates_required_endpoints(tmp_path) -> None:
    """News, Boosted, and Rashid exist and pass their module validators."""
    api_root = tmp_path / "api"
    api_directory = api_root / "v1"
    timestamp = datetime(2026, 11, 28, 12, 0, tzinfo=timezone.utc)

    generated = generate_all(
        api_directory,
        tmp_path / "cache",
        adapter=FixtureAdapter(),
        now=timestamp,
    )
    validated = validate_all(api_directory)

    assert {"news", "boosted", "rashid", "metadata"} <= set(generated)
    assert set(validated) == set(generated)
    for endpoint in ("news.json", "boosted.json", "rashid.json"):
        assert (api_directory / endpoint).is_file()


def test_pages_artifact_preserves_api_url_path(tmp_path) -> None:
    """Staging places api/v1 below the Pages artifact root."""
    api_root = tmp_path / "api"
    api_directory = api_root / "v1"
    api_directory.mkdir(parents=True)
    (api_directory / "news.json").write_text("{}", encoding="utf-8")
    nojekyll = tmp_path / ".nojekyll"
    nojekyll.write_text("", encoding="utf-8")
    site_directory = tmp_path / "site"

    prepare_pages(api_root, site_directory, nojekyll)

    assert (site_directory / "api" / "v1" / "news.json").is_file()
    assert (site_directory / ".nojekyll").is_file()
