"""HTTP session factory with retries and consistent request settings."""

from requests import Session
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

DEFAULT_TIMEOUT = (5, 30)
DEFAULT_USER_AGENT = "TibiaCompanionData/0.1 (+https://github.com/)"


def create_session(
    *,
    user_agent: str = DEFAULT_USER_AGENT,
    retries: int = 3,
    backoff_factor: float = 0.5,
    allowed_methods: frozenset[str] = frozenset({"GET", "HEAD", "OPTIONS"}),
    retry_after_max: int = 21600,
) -> Session:
    """Create a requests session with bounded retries for transient failures."""
    retry_policy = Retry(
        total=retries,
        connect=retries,
        read=retries,
        status=retries,
        backoff_factor=backoff_factor,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=allowed_methods,
        respect_retry_after_header=True,
        retry_after_max=retry_after_max,
    )
    adapter = HTTPAdapter(max_retries=retry_policy)
    session = Session()
    session.headers.update({"User-Agent": user_agent})
    session.mount("http://", adapter)
    session.mount("https://", adapter)
    return session


def get_text(
    session: Session,
    url: str,
    timeout: float | tuple[float, float] = DEFAULT_TIMEOUT,
) -> str:
    """Fetch a URL and return its text, raising for unsuccessful responses."""
    response = session.get(url, timeout=timeout)
    response.raise_for_status()
    return response.text
