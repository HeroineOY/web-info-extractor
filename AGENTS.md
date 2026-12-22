# AGENTS.md

Instructions for AI coding agents working on `web-info-extractor`. Keep changes minimal, verifiable, and aligned with the current development milestone.

## 1. Project Goal & Functional Contract

`web-info-extractor` is a lightweight Python package and CLI tool that fetches a web page by URL and extracts structured summary information:

- **Title**: Text inside `<title>` (stripped of leading/trailing whitespace); return `""` when `<title>` is missing or empty.
- **Links**: Valid `href` attributes from `<a>` tags, resolved from relative URLs to absolute URLs against the page URL, keeping only `http` and `https` schemes.
- **Deduplication & Count**: Deduplicate links while preserving first-appearance order, and report the deduplicated link count.
- **Edge Cases & Errors**: Handle pages with no title or no valid links gracefully; set an explicit timeout on every HTTP request and raise clear, meaningful exceptions on HTTP/network failures.

Expected CLI output format:

```text
Title: Example Page
Links: 2
- https://example.com/docs
- https://example.com/about
```

## 2. Tech Stack & Commands

- **Python**: `>=3.12` (`.python-version` is pinned to `3.12`)
- **Package & Environment Manager**: `uv` with `uv_build` backend (`pyproject.toml` + `uv.lock`)
- **Designated Runtime Dependencies**: `requests` (HTTP fetching), `beautifulsoup4` (HTML parsing)
- **Version Control**: Git on `main` using Conventional Commits (`chore:`, `docs:`, `feat:`, `test:`)
- **Planned Quality Tooling** (to be configured in later milestones): `pytest`, `pytest-cov`, `ruff`, `pre-commit`

Use `uv` for all environment and dependency operations — do not invoke global `pip`, `poetry`, or raw system `python`:

```bash
uv add <package>          # Add a runtime dependency
uv add --dev <package>    # Add a development dependency
uv sync                   # Sync environment from pyproject.toml / uv.lock
uv run web-info-extractor <url>  # Run the CLI entry point
```

## 3. Project Structure & Coding Standards

Current layout (`src/` package structure):

```text
web-info-extractor/
├── pyproject.toml                  # Project metadata, dependencies, CLI entry point
├── AGENTS.md                       # Agent instructions (this file)
└── src/
    └── web_info_extractor/
        └── __init__.py             # Package exports and CLI entry point (`main`)
```

Architecture & style rules:

- **Decouple parsing from I/O**: Separate pure HTML parsing into a dedicated function and HTTP fetching + extraction orchestration into a dedicated class, so parsing can be tested without network calls.
- **Keep core logic concise**: Target ~100 lines of core business logic (strictly <= 150 lines, excluding tests, config, comments, and blank lines).
- **Formatting & Typing**: Follow PEP 8 with an 88-character line limit; annotate public functions, methods, and return types explicitly; add brief docstrings for public APIs.
- **Simple CLI**: Use the standard library (e.g., `sys.argv` or `argparse`) wired to `[project.scripts]` (`web-info-extractor = "web_info_extractor:main"`). Do not add GUI, web frameworks, or heavy CLI frameworks.

## 4. Agent Boundaries

### Always
- Use `uv` commands to manage dependencies and run code.
- Set an explicit HTTP timeout when calling `requests`.
- Resolve relative links with `urllib.parse.urljoin` and filter strictly to `http`/`https` URLs.
- Preserve first-seen link order during deduplication.
- After making changes, report modified files, key design choices, and edge cases covered so the developer can review them.

### Ask First
- Before adding any third-party runtime dependency beyond `requests` and `beautifulsoup4`.
- Before changing the package name, CLI entry point (`web-info-extractor`), or public API signatures once established.

### Never
- Edit `uv.lock` manually or install packages with global `pip`.
- Write automated tests that rely on live external websites (always use Fake/Stub/Mock for HTTP).
- Bypass coverage checks with `# pragma: no cover` or overly broad coverage exclusions.
- Commit credentials, API keys, tokens, or `.venv` / build artifacts to Git.

## 5. Living Documentation Note

This is the initial pre-implementation version of `AGENTS.md`. After tests, coverage analysis, Ruff, and `pre-commit` are configured, update this file with the finalized directory layout, exact test/coverage commands, and lint/hook commands.
