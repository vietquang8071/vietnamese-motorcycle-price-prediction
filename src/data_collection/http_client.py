"""Sequential HTML retrieval for explicitly authorized HTTPS URLs."""

import math
import time
from collections.abc import Collection
from urllib.parse import urljoin, urlsplit

import requests
from bs4 import BeautifulSoup
from urllib3.exceptions import ReadTimeoutError


class AcquisitionError(Exception):
    """A safe failure summary without response bodies or request URLs."""

    def __init__(self, message: str, status_code: int | None = None,
                 retry_after: str | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.retry_after = retry_after


def _check_url(url: str) -> None:
    if not isinstance(url, str) or not url or any(c.isspace() for c in url):
        raise ValueError("Expected an absolute HTTPS URL")
    parts = urlsplit(url)
    host = (parts.hostname or "").rstrip(".")
    if (parts.scheme != "https" or not host or parts.username is not None
            or parts.port not in (None, 443) or "#" in url or "\\" in url
            or requests.Request("GET", url).prepare().url != url):
        raise ValueError("Expected a canonical HTTPS URL without credentials or #")
    # Source permissions remain unresolved for the entire Chotot domain.
    if host == "chotot.com" or host.endswith(".chotot.com"):
        raise ValueError("Chotot acquisition is not authorized")


class HttpClient:
    """Use one instance per sequential run. No destinations are enabled by default."""

    def __init__(
        self,
        allowed_urls: Collection[str] = (),
        *,
        connect_timeout: float = 5,
        read_timeout: float = 15,
        min_interval: float = 5,
        max_retries: int = 2,
        encoding: str = "utf-8",
    ) -> None:
        if isinstance(allowed_urls, str) or not isinstance(allowed_urls, Collection):
            raise ValueError("Provide a collection of allowed URLs")
        destinations = tuple(allowed_urls)
        for url in destinations:
            _check_url(url)
        for value in (connect_timeout, read_timeout, min_interval):
            if (type(value) not in (int, float)
                    or not math.isfinite(value) or value <= 0):
                raise ValueError("Expected positive finite timeouts and interval")
        if min_interval < 5:
            raise ValueError("Minimum interval is five seconds")
        if type(max_retries) is not int or not 0 <= max_retries <= 2:
            raise ValueError("Expected zero to two retries")
        try:
            " ".encode(encoding)
        except (LookupError, TypeError) as exc:
            raise ValueError("Invalid text encoding") from exc

        self._allowed = frozenset(destinations)
        self._timeout = (connect_timeout, read_timeout)
        self._interval = min_interval
        self._retries = max_retries
        self._encoding = encoding
        self._last_start = None
        self._session = requests.Session()
        self._session.trust_env = False
        self._closed = False

    def __enter__(self) -> "HttpClient":
        return self

    def __exit__(self, *args) -> None:
        self.close()

    def close(self) -> None:
        """Release pooled connections and prevent further use."""
        if not self._closed:
            self._session.close()
            self._closed = True

    def _wait(self, backoff: float) -> None:
        if self._last_start is not None:
            elapsed = time.monotonic() - self._last_start
            delay = max(self._interval - elapsed, backoff)
            if delay > 0:
                time.sleep(delay)
        self._last_start = time.monotonic()

    def validate_url(self, url: str) -> None:
        """Check the configured exact destination policy without sending a request."""
        if self._closed:
            raise RuntimeError("HTTP client is closed")
        if not isinstance(url, str) or url not in self._allowed:
            raise AcquisitionError("Destination is not permitted")

    def get_html(self, url: str) -> str:
        """Fetch one permitted HTML document or raise AcquisitionError."""
        visited = set()
        retries = 0
        backoff = 0
        while True:
            self.validate_url(url)
            visited.add(url)
            self._wait(backoff)
            status = None
            try:
                with self._session.get(
                    url, timeout=self._timeout, allow_redirects=False
                ) as response:
                    status = response.status_code
                    if status == 200:
                        return self._html(response)
                    if status in (301, 302, 303, 307, 308):
                        location = response.headers.get("Location")
                        if not location or not location.strip():
                            raise AcquisitionError("Missing Location", status)
                        url = urljoin(url, location)
                        if url in visited:
                            raise AcquisitionError("Redirect loop", status)
                        backoff = 0
                        continue
                    if status not in (500, 502, 503, 504):
                        after = None
                        if status == 429:
                            after = response.headers.get("Retry-After")
                        raise AcquisitionError(f"HTTP {status}", status, after)
            except requests.Timeout:
                pass
            except requests.ConnectionError as exc:
                # Requests wraps timeouts while consuming response bodies.
                if not exc.args or not isinstance(exc.args[0], ReadTimeoutError):
                    raise AcquisitionError("Connection failed") from None
            except (requests.RequestException, ValueError):
                raise AcquisitionError("Invalid HTTP response or redirect") from None

            if retries >= self._retries:
                raise AcquisitionError("Retry limit reached", status)
            backoff = self._interval * 2 ** retries
            retries += 1

    def _html(self, response: requests.Response) -> str:
        media = response.headers.get("Content-Type", "").split(";")[0].strip().lower()
        if media != "text/html":
            raise AcquisitionError("Expected text/html", 200)
        try:
            html = response.content.decode(self._encoding)
        except UnicodeError:
            raise AcquisitionError("Invalid HTML encoding", 200) from None
        if not BeautifulSoup(html, "html.parser").find("html"):
            raise AcquisitionError("Expected an HTML document", 200)
        return html
