"""Public API and command-line interface for web-info-extractor."""

from __future__ import annotations

import argparse
import sys

from .extractor import ExtractionError, PageInfo, WebInfoExtractor, parse_html

__all__ = [
    "ExtractionError",
    "PageInfo",
    "WebInfoExtractor",
    "main",
    "parse_html",
]


def main(argv: list[str] | None = None) -> int:
    """Run the web-info-extractor CLI."""
    parser = argparse.ArgumentParser(
        prog="web-info-extractor",
        description="Extract the title and unique HTTP/HTTPS links from a web page.",
    )
    parser.add_argument("url", help="Target HTTP or HTTPS URL to inspect.")
    parser.add_argument(
        "--timeout",
        type=float,
        default=10.0,
        help="HTTP request timeout in seconds (default: 10.0).",
    )
    args = parser.parse_args(argv)

    try:
        info = WebInfoExtractor(timeout=args.timeout).extract(args.url)
    except (ExtractionError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    print(info.format_summary())
    return 0
