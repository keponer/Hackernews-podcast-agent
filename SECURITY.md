# Security Policy

## Supported versions

Only the latest `main` branch (and the latest tagged release) receives
security fixes. Older tags are not patched — please upgrade before reporting.

## Reporting a vulnerability

Please report vulnerabilities **privately** via GitHub's
[private vulnerability reporting](https://github.com/keponer/Hackernews-podcast-agent/security/advisories/new)
(a maintainer will respond there). Do not open a public issue for security
problems, and do not attach real credentials, tokens, or private `.env` files
to any report or pull request.

## Threat model — read this before deploying

This project is a **local-first CLI tool**. It is not designed to be hosted as
a network service:

- **The bundled TTS server (`tts_server/`) has no authentication.** It binds
  to `127.0.0.1` by default. Never expose it to an untrusted network; if you
  change the bind address, put authentication and TLS in front of it yourself.
- **The pipeline fetches arbitrary article URLs** linked from Hacker News
  (via the local Jina Reader service, and directly for PDFs, capped at 25 MB).
  Do not wrap the pipeline in a public API without adding your own SSRF/URL
  policy.
- **Secrets live in `.env`** (Telegram bot token, optional API keys). `.env`
  is gitignored and pre-commit hooks (gitleaks) plus GitHub push protection
  are set up to keep it that way — but never commit it or paste it into logs,
  issues, or screenshots. If a token ever leaks, revoke it (e.g. BotFather
  `/revoke` for Telegram) and rotate it.
- **Test fixtures under `tests/resources/`** contain scraped Hacker News
  article text kept for functional tests. They are regenerable with
  `scripts/fetch_hn_fixtures.py`. If you are a rights holder and want content
  removed, report it privately via the link above.

## Hardening already in place

- No shell invocation, `eval`, or pickle loading in the application code.
- Parameterized SQL in the SQLite cache.
- Size-capped request bodies and PDF downloads; generic error responses from
  the TTS server (details stay in server logs).
- Dependency updates via Dependabot; dependency auditing in CI.
