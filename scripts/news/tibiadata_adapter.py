"""TibiaData v5 HTTP client and upstream-to-domain mapping adapter."""

from __future__ import annotations

from typing import Any
from urllib.parse import quote

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from scripts.news.models import NewsItem

TIBIADATA_API_BASE = "https://api.tibiadata.com/v5"
DEFAULT_TIMEOUT = (5, 30)
DEFAULT_USER_AGENT = (
    "TibiaCompanionData/1.0 "
    "(+https://github.com/codejupi/tibia-companion-data)"
)


class TibiaDataError(RuntimeError):
    """Raised when TibiaData cannot provide a valid response."""


class TibiaDataAdapter:
    """Fetch TibiaData v5 data and expose only Tibia Companion domain models."""

    def __init__(
        self,
        *,
        base_url: str = TIBIADATA_API_BASE,
        timeout: float | tuple[float, float] = DEFAULT_TIMEOUT,
        session: requests.Session | None = None,
        retries: int = 3,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.session = session or self._create_session(retries)

    @staticmethod
    def _create_session(retries: int) -> requests.Session:
        """Create a requests session with bounded retry for transient responses."""
        retry_policy = Retry(
            total=retries,
            connect=retries,
            read=retries,
            status=retries,
            backoff_factor=1,
            status_forcelist=(429, 500, 502, 503, 504),
            allowed_methods=frozenset({"GET"}),
            respect_retry_after_header=True,
            retry_after_max=60,
        )
        adapter = HTTPAdapter(max_retries=retry_policy)
        client = requests.Session()
        client.headers.update({
            "Accept": "application/json",
            "User-Agent": DEFAULT_USER_AGENT,
        })
        client.mount("https://", adapter)
        client.mount("http://", adapter)
        return client

    def fetch_news_list(self) -> list[NewsItem]:
        """Fetch and map the latest TibiaData news listing."""
        payload = self._get_json("/news/latest")
        raw_news = payload.get("news")
        if not isinstance(raw_news, list):
            raise TibiaDataError("TibiaData News list response has no news array")
        if any(not isinstance(item, dict) for item in raw_news):
            raise TibiaDataError("TibiaData News list contains a malformed item")
        return [self._map_summary(item) for item in raw_news]

    def fetch_news_detail(self, news_id: str) -> NewsItem:
        """Fetch and map one article detail by its Tibia news ID."""
        if not news_id.isdigit():
            raise TibiaDataError(f"Invalid TibiaData news id: {news_id!r}")
        payload = self._get_json(f"/news/id/{quote(news_id, safe='')}")
        raw_news = payload.get("news")
        if not isinstance(raw_news, dict):
            raise TibiaDataError(
                f"TibiaData detail response for news {news_id} has no news object"
            )
        detail = self._map_detail(raw_news)
        if detail.id != news_id:
            raise TibiaDataError(
                f"TibiaData returned news {detail.id!r} for requested id {news_id!r}"
            )
        return detail

    def fetch_boosted_creature(self) -> dict[str, str]:
        """Fetch the current boosted creature from the v5 creatures endpoint."""
        payload = self._get_json("/creatures")
        creatures = payload.get("creatures")
        boosted = creatures.get("boosted") if isinstance(creatures, dict) else None
        if not isinstance(boosted, dict):
            raise TibiaDataError(
                "TibiaData /creatures response has no creatures.boosted object"
            )
        return {
            "name": self._required_text(
                boosted.get("name"),
                "creatures.boosted.name",
            ),
            "race": self._required_text(
                boosted.get("race"),
                "creatures.boosted.race",
            ),
            "image_url": self._as_text(boosted.get("image_url")),
        }

    def fetch_boosted_boss(self) -> dict[str, str]:
        """Fetch the current boosted boss from the v5 boostable bosses endpoint."""
        payload = self._get_json("/boostablebosses")
        bosses = payload.get("boostable_bosses")
        boosted = bosses.get("boosted") if isinstance(bosses, dict) else None
        if not isinstance(boosted, dict):
            raise TibiaDataError(
                "TibiaData /boostablebosses response has no "
                "boostable_bosses.boosted object"
            )
        return {
            "name": self._required_text(
                boosted.get("name"),
                "boostable_bosses.boosted.name",
            ),
            "image_url": self._as_text(boosted.get("image_url")),
        }

    def _get_json(self, endpoint: str) -> dict[str, Any]:
        """Request a TibiaData endpoint and validate its HTTP and JSON response."""
        url = f"{self.base_url}{endpoint}"
        try:
            response = self.session.get(url, timeout=self.timeout)
        except requests.Timeout as error:
            raise TibiaDataError(f"TibiaData request timed out: {url}") from error
        except requests.exceptions.RetryError as error:
            raise TibiaDataError(
                "TibiaData rate limit or transient error persisted after retries: "
                f"{url}"
            ) from error
        except requests.RequestException as error:
            raise TibiaDataError(f"TibiaData request failed: {url}: {error}") from error

        if response.status_code == 404:
            raise TibiaDataError(f"TibiaData resource not found (404): {url}")
        if response.status_code == 429:
            raise TibiaDataError(f"TibiaData rate limit exceeded (429): {url}")
        if response.status_code >= 500:
            raise TibiaDataError(
                f"TibiaData server error ({response.status_code}): {url}"
            )
        try:
            response.raise_for_status()
        except requests.HTTPError as error:
            raise TibiaDataError(
                f"TibiaData request rejected ({response.status_code}): {url}"
            ) from error

        try:
            payload = response.json()
        except (requests.exceptions.JSONDecodeError, ValueError) as error:
            raise TibiaDataError(f"TibiaData returned invalid JSON: {url}") from error
        if not isinstance(payload, dict):
            raise TibiaDataError(f"TibiaData returned an invalid JSON object: {url}")
        if "error" in payload:
            raise TibiaDataError(f"TibiaData API error: {payload['error']}")
        information = payload.get("information")
        status = information.get("status") if isinstance(information, dict) else None
        api_status = status.get("http_code") if isinstance(status, dict) else None
        if isinstance(api_status, int) and not 200 <= api_status < 300:
            raise TibiaDataError(
                f"TibiaData API reported HTTP {api_status}: {url}"
            )
        return payload

    @staticmethod
    def _map_summary(raw: dict[str, Any]) -> NewsItem:
        """Map a TibiaData NewsItem response to our NewsItem domain model."""
        return NewsItem(
            id=TibiaDataAdapter._required_id(raw.get("id")),
            title=TibiaDataAdapter._as_text(raw.get("news")),
            category=TibiaDataAdapter._as_text(raw.get("category")),
            date=TibiaDataAdapter._as_text(raw.get("date")),
            thumbnail=TibiaDataAdapter._as_text(raw.get("thumbnail")),
            url=TibiaDataAdapter._as_text(raw.get("url")),
            content="",
        )

    @staticmethod
    def _map_detail(raw: dict[str, Any]) -> NewsItem:
        """Map a TibiaData News response to our NewsItem domain model."""
        return NewsItem(
            id=TibiaDataAdapter._required_id(raw.get("id")),
            title=TibiaDataAdapter._as_text(raw.get("title")),
            category=TibiaDataAdapter._as_text(raw.get("category")),
            date=TibiaDataAdapter._as_text(raw.get("date")),
            thumbnail=TibiaDataAdapter._as_text(raw.get("thumbnail")),
            url=TibiaDataAdapter._as_text(raw.get("url")),
            content=TibiaDataAdapter._as_text(raw.get("content_html"))
            or TibiaDataAdapter._as_text(raw.get("content")),
        )

    @staticmethod
    def _required_id(value: Any) -> str:
        """Convert a valid positive upstream numeric ID to a domain string."""
        if isinstance(value, bool) or not isinstance(value, (str, int)):
            raise TibiaDataError("TibiaData news item has an invalid id")
        item_id = str(value)
        if not item_id.isdigit():
            raise TibiaDataError("TibiaData news item has an invalid id")
        return item_id

    @staticmethod
    def _as_text(value: Any) -> str:
        """Normalize an optional upstream string to the domain string type."""
        return value.strip() if isinstance(value, str) else ""

    @staticmethod
    def _required_text(value: Any, field: str) -> str:
        """Return a required non-empty upstream string."""
        if not isinstance(value, str) or not value.strip():
            raise TibiaDataError(f"TibiaData response has an invalid {field}")
        return value.strip()
