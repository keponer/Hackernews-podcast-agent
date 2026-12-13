# Changelog

All notable changes to this project are documented here. The format is based
on [Keep a Changelog](https://keepachangelog.com/), and this project adheres
to [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- First public release preparation: MIT licensing, GitHub CI (lint, type
  check, unit tests, dependency audit), Dependabot, pre-commit hooks with
  secret scanning, `SECURITY.md`, `CONTRIBUTING.md`, and this changelog.

### Changed

- `tts_server` now binds to loopback (`127.0.0.1`) by default, caps request
  size, returns generic errors, and no longer leaks absolute paths via
  `/health`.
- Scraper PDF downloads are streamed with a 25 MB size cap.
- Python floor raised to 3.10; `uv` is the canonical environment tool.

## [0.1.0]

First tagged release of the HackerNews Podcast Agent: deterministic pipeline
(Hacker News → scrape → summarize → script → TTS audio → MP3 → optional
Telegram delivery) with the bundled Qwen3-TTS MLX server.
