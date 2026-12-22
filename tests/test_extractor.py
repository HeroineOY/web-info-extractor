"""Offline automated tests for web_info_extractor."""

from __future__ import annotations

from dataclasses import dataclass

import pytest
import requests

from web_info_extractor import (
    ExtractionError,
    PageInfo,
    WebInfoExtractor,
    main,
    parse_html,
)


@dataclass
class FakeResponse:
    """Minimal HTTP response stub for offline testing."""

    text: str
    url: str = ""
    status_error: requests.HTTPError | None = None

    def raise_for_status(self) -> None:
        if self.status_error is not None:
            raise self.status_error


class FakeSession:
    """Fake requests.Session recording calls without touching the network."""

    def __init__(
        self,
        response: FakeResponse | None = None,
        error: requests.RequestException | None = None,
    ) -> None:
        self._response = response
        self._error = error
        self.calls: list[tuple[str, float]] = []

    def get(self, url: str, timeout: float) -> FakeResponse:
        self.calls.append((url, timeout))
        if self._error is not None:
            raise self._error
        assert self._response is not None
        return self._response


def test_parse_html_extracts_title_resolves_relative_and_deduplicates_links() -> None:
    html = """
    <html>
      <head><title>  Example Page  </title></head>
      <body>
        <a href="/docs">Documentation</a>
        <a href="https://example.com/about">About</a>
        <a href="/docs">Duplicate Docs</a>
        <a href="guide/start.html">Relative Path</a>
        <a href="http://other.example.org/news">HTTP Link</a>
      </body>
    </html>
    """
    info = parse_html(html, "https://example.com/portal/index.html")

    assert info == PageInfo(
        title="Example Page",
        links=[
            "https://example.com/docs",
            "https://example.com/about",
            "https://example.com/portal/guide/start.html",
            "http://other.example.org/news",
        ],
    )
    assert info.link_count == 4
    assert info.format_summary() == (
        "Title: Example Page\n"
        "Links: 4\n"
        "- https://example.com/docs\n"
        "- https://example.com/about\n"
        "- https://example.com/portal/guide/start.html\n"
        "- http://other.example.org/news"
    )


def test_parse_html_handles_missing_and_blank_title() -> None:
    no_title_html = '<html><body><a href="/a">A</a></body></html>'
    blank_title_html = "<html><head><title>   </title></head><body></body></html>"

    no_title_info = parse_html(no_title_html, "https://example.com/")
    blank_title_info = parse_html(blank_title_html, "https://example.com/")

    assert no_title_info.title == ""
    assert no_title_info.links == ["https://example.com/a"]
    assert blank_title_info.title == ""
    assert blank_title_info.links == []
    assert blank_title_info.link_count == 0


def test_parse_html_filters_invalid_and_non_http_links() -> None:
    html = """
    <html>
      <head><title>No Valid Links</title></head>
      <body>
        <a>No Href</a>
        <a href="">Empty Href</a>
        <a href="   ">Whitespace Href</a>
        <a href="mailto:user@example.com">Email</a>
        <a href="javascript:void(0)">JS</a>
        <a href="ftp://files.example.com/a.zip">FTP</a>
        <a href="http://">Missing Host</a>
      </body>
    </html>
    """
    info = parse_html(html, "https://example.com/")

    assert info.title == "No Valid Links"
    assert info.links == []
    assert info.link_count == 0
    assert info.format_summary() == "Title: No Valid Links\nLinks: 0"


def test_extractor_resolves_relative_links_against_redirected_url() -> None:
    fake_session = FakeSession(
        response=FakeResponse(
            text="<title>Redirected</title><a href='next.html'>Next</a>",
            url="https://example.com/blog/post/",
        )
    )
    extractor = WebInfoExtractor(
        timeout=5.0,
        session=fake_session,  # type: ignore[arg-type]
    )

    info = extractor.extract("  http://example.com/old  ")

    assert fake_session.calls == [("http://example.com/old", 5.0)]
    assert info.title == "Redirected"
    assert info.links == ["https://example.com/blog/post/next.html"]


def test_extractor_falls_back_to_target_url_when_response_url_is_empty() -> None:
    fake_session = FakeSession(
        response=FakeResponse(
            text="<title>Fallback</title><a href='/docs'>Docs</a>",
            url="",
        )
    )
    extractor = WebInfoExtractor(session=fake_session)  # type: ignore[arg-type]

    info = extractor.extract("https://example.com/")

    assert info.links == ["https://example.com/docs"]


def test_extractor_raises_extraction_error_on_timeout_and_http_status() -> None:
    timeout_session = FakeSession(error=requests.Timeout("timed out"))
    timeout_extractor = WebInfoExtractor(
        timeout=3.0,
        session=timeout_session,  # type: ignore[arg-type]
    )
    with pytest.raises(ExtractionError, match="Failed to fetch https://example.com/"):
        timeout_extractor.extract("https://example.com/")
    assert timeout_session.calls == [("https://example.com/", 3.0)]

    http_error_session = FakeSession(
        response=FakeResponse(
            text="Not Found",
            url="https://example.com/missing",
            status_error=requests.HTTPError("404 Client Error"),
        )
    )
    http_error_extractor = WebInfoExtractor(
        session=http_error_session,  # type: ignore[arg-type]
    )
    with pytest.raises(ExtractionError, match="404 Client Error"):
        http_error_extractor.extract("https://example.com/missing")


@pytest.mark.parametrize("bad_timeout", [0, -1.5])
def test_extractor_rejects_non_positive_timeout(bad_timeout: float) -> None:
    with pytest.raises(ValueError, match="timeout must be greater than 0"):
        WebInfoExtractor(timeout=bad_timeout)


@pytest.mark.parametrize("bad_url", ["ftp://example.com", "not-a-url", "https://"])
def test_extractor_rejects_invalid_url(bad_url: str) -> None:
    extractor = WebInfoExtractor(session=FakeSession())  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="Invalid HTTP/HTTPS URL"):
        extractor.extract(bad_url)


def test_cli_main_prints_summary_on_success(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    expected = PageInfo(
        title="Example Page",
        links=["https://example.com/docs", "https://example.com/about"],
    )

    def fake_extract(self: WebInfoExtractor, url: str) -> PageInfo:
        assert self.timeout == 7.5
        assert url == "https://example.com/"
        return expected

    monkeypatch.setattr(WebInfoExtractor, "extract", fake_extract)

    exit_code = main(["https://example.com/", "--timeout", "7.5"])
    captured = capsys.readouterr()

    assert exit_code == 0
    assert captured.err == ""
    assert captured.out == (
        "Title: Example Page\n"
        "Links: 2\n"
        "- https://example.com/docs\n"
        "- https://example.com/about\n"
    )


def test_cli_main_prints_error_and_returns_nonzero_on_failure(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    def fake_extract(self: WebInfoExtractor, url: str) -> PageInfo:
        raise ExtractionError(f"Failed to fetch {url}: connection refused")

    monkeypatch.setattr(WebInfoExtractor, "extract", fake_extract)

    exit_code = main(["https://example.com/"])
    captured = capsys.readouterr()

    assert exit_code == 1
    assert captured.out == ""
    assert (
        "Error: Failed to fetch https://example.com/: connection refused"
        in captured.err
    )
