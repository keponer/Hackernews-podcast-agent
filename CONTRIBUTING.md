# Contributing

Thanks for your interest in the HackerNews Podcast Agent. This guide covers
everything you need to make a change.

## Development setup

Prerequisites: Python 3.10+, [`uv`](https://docs.astral.sh/uv/), FFmpeg, Docker.

```bash
git clone https://github.com/keponer/Hackernews-podcast-agent.git
cd Hackernews-podcast-agent
make venv        # uv sync --extra dev (main project)
make sync-tts    # uv sync --project tts_server --extra dev (TTS server)
cp .env.example .env
```

Optional but recommended — install the pre-commit hooks (formatting + secret
scanning):

```bash
uvx pre-commit install
```

## Making changes

- Follow the existing service-based structure (`src/services/`, `src/pipeline/`,
  `src/prompts/`, `src/config/`). See
  [docs/architecture/overview.md](docs/architecture/overview.md) for design
  context and `docs/architecture/decisions/` for past decisions.
- Keep configuration in `src/config/` settings classes; never hardcode paths,
  URLs, or credentials.
- Match the surrounding style: Black (88 cols) + Ruff, strict mypy.
- Add or update tests for behavior changes.

## Running checks

```bash
make check       # ruff + black --check + mypy + unit tests
make test-tts    # tts_server test suite (MLX is mocked; runs anywhere)
make format      # auto-format with Black + Ruff
```

Test layout:

| Suite | Location | Needs live services? |
|-------|----------|----------------------|
| Unit | `tests/unit/` | No (mocked) — runs in CI |
| TTS server unit | `tts_server/tests/` | No (MLX mocked) — runs in CI |
| Integration | `tests/integration/` | Yes (LLM/TTS/reader/Telegram) |
| Functional | `tests/functional/` | Yes, uses fixtures in `tests/resources/` |
| End-to-end | `tests/e2e/` | Yes |

Copy `.env.test.example` to `.env.test` when running integration suites. CI
only runs the unit suites; integration/e2e are run manually by maintainers.

The files under `tests/resources/` are fixture snapshots (scraped HN articles
and generated summaries/scripts) used by the functional tests. Regenerate them
with `scripts/fetch_hn_fixtures.py`, `scripts/generate_summary_fixtures.py`,
and `scripts/generate_script_fixtures.py` when the underlying content changes.

## Pull requests

1. Branch from `main`, keep changes focused.
2. Ensure `make check` and `make test-tts` pass.
3. Never commit `.env`, tokens, or other secrets — CI and push protection
   will reject them.
4. Describe *what* changed and *why*; link related issues.

## Code of conduct

This project follows the [Contributor Covenant](CODE_OF_CONDUCT.md). Be
respectful and constructive.
