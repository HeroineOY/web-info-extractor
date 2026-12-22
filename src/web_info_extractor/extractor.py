"""Core HTML parsing and web page information extraction logic."""

from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

ALLOWED_SCHEMES = frozenset({"http", "https"})


class ExtractionError(RuntimeError):
    """Raised when fetching a web page fails."""


@dataclass(frozen=True, slots=True)
class PageInfo:
    """Structured title and deduplicated HTTP/HTTPS links extracted from a page."""

    title: str
    links: list[str]

    @property
    def link_count(self) -> int:
        """Return the number of unique extracted links."""
        return len(self.links)

    def format_summary(self) -> str:
        """Format extracted page information for human-readable CLI output."""
        lines = [f"Title: {self.title}", f"Links: {self.link_count}"]
        lines.extend(f"- {link}" for link in self.links)
        return "\n".join(lines)


def parse_html(html: str, base_url: str) -> PageInfo:
    """Parse HTML content to extract the title and unique absolute HTTP/HTTPS links."""
    soup = BeautifulSoup(html, "html.parser")
    title = soup.title.get_text().strip() if soup.title else ""

    links: list[str] = []
    seen: set[str] = set()
    for anchor in soup.find_all("a", href=True):
        href = str(anchor["href"]).strip()
        if not href:
            continue
        absolute_url = urljoin(base_url, href)
        parsed = urlparse(absolute_url)
        if parsed.scheme not in ALLOWED_SCHEMES or not parsed.netloc:
            continue
        if absolute_url not in seen:
            seen.add(absolute_url)
            links.append(absolute_url)

    return PageInfo(title=title, links=links)


class WebInfoExtractor:
    """Fetch web pages over HTTP(S) and extract their title and links."""

    def __init__(
        self,
        timeout: float = 10.0,
        session: requests.Session | None = None,
    ) -> None:
        if timeout <= 0:
            raise ValueError("timeout must be greater than 0")
        self.timeout = timeout
        self._session = session or requests.Session()

    def fetch_page(self, url: str) -> tuple[str, str]:
        """Fetch raw HTML and final URL (after redirects) with timeout protection."""
        target_url = url.strip()
        parsed = urlparse(target_url)
        if parsed.scheme not in ALLOWED_SCHEMES or not parsed.netloc:
            raise ValueError(f"Invalid HTTP/HTTPS URL: {url!r}")

        try:
            response = self._session.get(target_url, timeout=self.timeout)
            response.raise_for_status()
        except requests.RequestException as exc:
            raise ExtractionError(f"Failed to fetch {target_url}: {exc}") from exc

        final_url = response.url or target_url
        return response.text, final_url

    def extract(self, url: str) -> PageInfo:
        """Fetch a page and return its parsed title and deduplicated links."""
        html, final_url = self.fetch_page(url)
        return parse_html(html, final_url)
