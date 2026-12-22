# AGENTS.md

Instructions for AI coding agents working on `web-info-extractor`. Keep changes minimal, tested, and compliant with the project's quality gates.

## 1. Project Goal & Functional Contract

`web-info-extractor` is a lightweight Python package and CLI tool that fetches a web page by URL and extracts structured summary information:

- **Title**: Text inside `<title>` (stripped of leading/trailing whitespace); return `""` when `<title>` is missing or blank.
- **Links**: Valid `href` attributes from `<a>` tags, resolved from relative URLs to absolute URLs against the final page URL (`response.url` after redirects, falling back to the requested URL), keeping only `http` and `https` links with a non-empty host (`netloc`).
- **Deduplication & Count**: Deduplicate links while preserving first-appearance order and expose `PageInfo.link_count`.
- **Edge Cases & Errors**: Reject non-positive `timeout` and non-HTTP(S) URLs with `ValueError`; enforce an explicit HTTP timeout on every request and wrap `requests.RequestException` failures into `ExtractionError`.

Expected CLI output format:

```text
Title: Example Page
Links: 2
- https://example.com/docs
- https://example.com/about
```

## 2. Tech Stack & Executable Commands

- **Python**: `>=3.12` (`.python-version` pinned to `3.12`)
- **Package & Environment Manager**: `uv` with `uv_build` backend (`pyproject.toml` + `uv.lock`)
- **Runtime Dependencies**: `requests`, `beautifulsoup4`
- **Dev & Quality Dependencies**: `pytest`, `pytest-cov`, `ruff`, `pre-commit`
- **Version Control**: Git on `main` using Conventional Commits (`chore:`, `docs:`, `feat:`, `test:`)

Always run project tools via `uv` — never invoke global `pip`, `poetry`, or raw system `python`:

```bash
# Environment & dependencies
uv sync
uv add <package>
uv add --dev <package>

# Run CLI
uv run web-info-extractor <url>
uv run web-info-extractor <url> --timeout 10

# Run tests & coverage
uv run pytest
uv run pytest --cov=web_info_extractor --cov-branch --cov-report=term-missing

# Lint, format & pre-commit
uv run ruff check .
uv run ruff format --check .
uv run pre-commit install
uv run pre-commit run --all-files
```

## 3. Project Structure & Architecture

```text
web-info-extractor/
├── pyproject.toml                       # Metadata, dependencies, CLI script, Ruff config
├── uv.lock                              # Locked dependency graph (managed by uv only)
├── .pre-commit-config.yaml              # Git pre-commit hooks (ruff-check, ruff-format)
├── AGENTS.md                            # Agent instructions (this file)
├── src/
│   └── web_info_extractor/
│       ├── __init__.py                  # Public exports & argparse CLI entry point (`main`)
│       └── extractor.py                 # `ExtractionError`, `PageInfo`, `parse_html`, `WebInfoExtractor`
└── tests/
    └── test_extractor.py                # Offline pytest suite using FakeSession/FakeResponse & monkeypatch
```

Architecture & coding rules:

- **Decoupled design**: Keep pure HTML parsing in `parse_html(html, base_url)` and HTTP I/O in `WebInfoExtractor.fetch_page(url)` / `extract(url)` with injectable `session` for offline testing.
- **Concise core**: Keep core business logic in `src/web_info_extractor/` around ~100 lines (strictly <= 150 lines, excluding tests, config, comments, docstrings, and blank lines).
- **Style & typing**: Ruff enforces `line-length = 88`, `target-version = "py312"`, and lint rules `["E4", "E7", "E9", "F", "I"]`. Annotate all public signatures and keep brief docstrings.

## 4. Testing & Quality Gates

- **Offline-only tests**: Never call live external websites in `tests/` (even static sites like `example.com` change over time). Always inject `FakeSession`/`FakeResponse` or use `monkeypatch`.
- **Coverage requirements**: Maintain **100% statement coverage** and **>= 50% branch coverage** (currently 100% statements and 100% branches across `src/web_info_extractor/`) with meaningful behavioral assertions.
- **Git hooks**: `.pre-commit-config.yaml` runs `astral-sh/ruff-pre-commit` (`ruff-check` and `ruff-format --check`) before every commit.

## 5. Agent Boundaries & Definition of Done

### Always
- Use `uv` commands for dependencies, tests, linting, and CLI execution.
- Resolve relative links against the post-redirect `response.url` (with fallback to `target_url`).
- Verify every change passes `pytest --cov`, `ruff check .`, `ruff format --check .`, and `pre-commit run --all-files` before finishing.
- Summarize modified files, design choices, and verification results for human review.

### Ask First
- Before adding any third-party runtime dependency beyond `requests` and `beautifulsoup4`.
- Before changing the package name, CLI entry point (`web-info-extractor`), or public API signatures.

### Never
- Edit `uv.lock` manually or install packages with global `pip`.
- Add GUI, web frameworks, or heavy CLI frameworks.
- Depend on live external websites in automated tests.
- Use `# pragma: no cover` or coverage exclusion rules to inflate coverage numbers.
- Commit credentials, tokens, `.venv/`, `.coverage`, or cache directories to Git.
