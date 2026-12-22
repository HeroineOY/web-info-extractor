# web-info-extractor

A lightweight Python package and command-line tool that extracts the page title and deduplicated absolute HTTP/HTTPS links from web pages.

## Requirements

- Python `>=3.12`
- `uv` (recommended for development, testing, and building)

## Installation

Install from a built Wheel in an isolated Python environment:

```bash
uv pip install dist/web_info_extractor-0.1.0-py3-none-any.whl
```

For local development:

```bash
uv sync
```

## Usage

### Command Line

```bash
web-info-extractor https://example.com
web-info-extractor https://example.com --timeout 10
```

Or via `uv` inside the repository:

```bash
uv run web-info-extractor https://example.com
```

### Python API

```python
from web_info_extractor import WebInfoExtractor, parse_html

# Parse an HTML string offline
info = parse_html(
    "<html><head><title>Demo</title></head><body><a href='/docs'>Docs</a></body></html>",
    base_url="https://example.com/",
)
print(info.format_summary())

# Fetch and parse a live web page
extractor = WebInfoExtractor(timeout=10.0)
page_info = extractor.extract("https://example.com/")
print(page_info.title, page_info.link_count)
```

## Development & Quality Checks

```bash
# Run offline unit tests and coverage report
uv run pytest --cov=web_info_extractor --cov-branch --cov-report=term-missing

# Lint and format checks
uv run ruff check .
uv run ruff format --check .

# Build Wheel and sdist
uv build
```
