# HackerNews Podcast Agent — Project Purpose & Plan

## Purpose

This project creates an **automated weekly podcast generator** powered by AI. Every week, a Python script:

1. **Fetches the Top 10 stories** from Hacker News via its public API
2. **Reads and processes** each story's source content and community comments
3. **Summarizes** the information using a local LLM
4. **Generates podcast scripts** — both a weekly roundup and individual deep-dives
5. **Converts scripts to audio** using a Text-to-Speech (TTS) LLM

The end result is **11 audio files per week**: one summary episode covering all 10 stories, plus one dedicated episode per story.

---

## High-Level Architecture

```mermaid
flowchart LR
    A[Hacker News API] --> B[Fetch Top 10 Stories]
    B --> C[Read Source & Comments]
    C --> D[Local LLM — Summarize & Script]
    D --> E1[Weekly Roundup Script]
    D --> E2[Per-Story Scripts x10]
    E1 --> F[TTS LLM — Audio Generation]
    E2 --> F
    F --> G[11 Podcast Audio Files]
```

---

## Pipeline Stages

### Stage 1 — Data Collection

| Step | Description |
|------|-------------|
| 1.1  | Connect to the [Hacker News API](https://github.com/HackerNews/API) |
| 1.2  | Retrieve the current Top Stories and select the top 10 |
| 1.3  | For each story, fetch metadata (title, URL, score, author, time) |
| 1.4  | For each story, fetch the comment tree (top-level + nested) |
| 1.5  | For each story, scrape/read the source article content |

### Stage 2 — Content Processing (Local LLM)

| Step | Description |
|------|-------------|
| 2.1  | Summarize each source article into key points |
| 2.2  | Summarize and distill the most insightful comments per story |
| 2.3  | Generate a **per-story podcast script** (conversational dialog, 5–10 min / 750–1400 words each) |
| 2.4  | Generate a **weekly roundup podcast script** (overview of all 10 stories, 20–25 min / 2800–3500 words) |

### Stage 3 — Audio Generation (TTS LLM)

| Step | Description |
|------|-------------|
| 3.1  | Convert each per-story script to audio (10 episodes) |
| 3.2  | Convert the weekly roundup script to audio (1 episode) |
| 3.3  | Save all audio files with proper naming and metadata |

---

## Technical Components

### Services (under `src/services/`)

| Service | Purpose |
|------|---------|
| `hackernews/` | Fetch top stories, story details, and comments from the HN API |
| `scraper/` | Read and extract article content from source URLs |
| `summarizer/` | Summarize articles and comments using local LLM |
| `scriptwriter/` | Generate podcast dialog scripts using local LLM |
| `tts/` | Convert scripts to audio using a TTS-specialized LLM |
| `audio_converter/` | Compress WAV audio files into MP3 format |

### Pipeline (under `src/pipeline/`)

| Module | Purpose |
|--------|---------|
| `orchestrator` | Orchestrates the full weekly pipeline end-to-end using deterministic execution |
| `content_step` | Handles data collection (fetch stories, scrape sources, fetch comments) |
| `podcast_step` | Handles content processing (summarization + script generation) |
| `audio_step` | Handles TTS conversion and audio file output |

### Configuration (under `src/config/`)

| Setting | Description |
|---------|-------------|
| `TOP_STORIES_COUNT` | Number of top stories to process (default: 10) |
| `LOCAL_LLM_API_BASE` | URL for the local LLM (summarization + scripting) |
| `LOCAL_LLM_API_KEY` | API key for local LLM (if any) |
| `LOCAL_LLM_MODEL` | Model name for local LLM |
| `TTS_LLM_ENDPOINT` | URL/config for the TTS LLM |
| `OUTPUT_DIR` | Directory where generated audio files are saved |
| `PODCAST_STYLE` | Prompt style for script generation (conversational, formal, etc.) |

---

## To-Do List

> This list will evolve as we discover challenges and new requirements.

### Phase 1 — Data Collection

- [x] Hacker News API integration (`src/services/hackernews/`)
  - [x] Fetch top stories list
  - [x] Fetch story details (title, URL, score, author)
  - [x] Fetch comment trees per story
  - [x] Fetch weekly top stories
  - [x] Models: `Story`, `Comment`
  - [x] Unit tests
- [x] Web scraper for source articles (`src/services/scraper/`)
  - [x] Extract article text from URLs
  - [x] Handle edge cases (paywalls, PDFs, dead links)
  - [x] Model: `ArticleContent`
  - [x] Unit tests

### Phase 2 — Content Processing (Local LLM)

- [x] Local LLM setup and configuration
  - [x] Choose and configure LLM provider (Ollama, etc.)
  - [x] Add settings to `src/config/settings.py`
- [x] Summarizer service (`src/services/summarizer/`)
  - [x] Summarize articles
  - [x] Summarize/distill comments
  - [x] Prompt templates (`src/prompts/summarizer.py`) — env-configurable sizing
  - [x] Per-service settings (`src/config/summarizer_settings.py`)
  - [x] Unit tests
- [x] Podcast script writer (`src/services/scriptwriter/`)
  - [x] Generate per-story dialog scripts (×10)
  - [x] Generate weekly roundup script (×1)
  - [x] Prompt templates (`src/prompts/scriptwriter.py`)
  - [x] Unit tests

### Phase 3 — Audio Generation (TTS LLM)

- [x] TTS integration (`src/services/tts/`)
  - [x] Choose and configure TTS provider
  - [x] Convert scripts → audio files
  - [x] Naming and metadata for output files
  - [x] Unit tests
- [x] Audio compression service (`src/services/audio_converter/`)
  - [x] Convert WAV -> MP3 via pydub
  - [x] Unit tests

### Phase 4 — Pipeline Orchestration

- [x] Content collection step (`src/pipeline/content_step.py`)
- [x] Podcast generation step (`src/pipeline/podcast_step.py`)
- [x] Audio generation step (`src/pipeline/audio_step.py`)
- [x] Pipeline orchestrator (`src/pipeline/orchestrator.py`)
- [x] Integration tests for the services
- [x] Functional tests for summarizer with real HN fixtures
- [x] Functional tests for scriptwriter with summary fixtures
- [x] Functional tests for TTS service with script fixtures

### Phase 5 — Runner & Delivery

- [x] CLI entry point (`src/main.py`)
- [x] Finalize configuration and `.env.example`
- [x] Update `README.md` with usage instructions
- [ ] Set up weekly scheduling (cron or equivalent) - *Skipped intentionally: relying on external tools for scheduling.*
- [x] Telegram Delivery Channel integration (`src/services/telegram/`)

### Spikes & Research

- [x] **Spike: TTS model selection** — Evaluate local TTS models and pick one (Decided on Qwen3-TTS; the original spike scripts were removed from the public tree after `tts_server/` landed)
- [x] **Spike: Audio output format** — Spiked VibeVoice and Qwen3-TTS local inference and output format (.wav works).
- [x] **Spike: Telegram Delivery Channel** — Researched Bot + Channel integration for automated audio delivery (See `docs/architecture/decisions/0003-telegram-delivery-channel.md`).
- [x] **Spike: Qwen3-TTS MLX Optimization** — Implemented optimized MLX version of Qwen3-TTS for Apple Silicon.
- [ ] **Spike: Dual-host podcast format** — After single narrator works, explore 2-host dialog

### Discovered Issues & Extras

> _Add items here as they come up during development._

- [x] **Transition Web Scraper to Jina AI Reader**
  - [x] Update Project Plan and Configuration with `READER_URL`
  - [x] Create `ScraperReaderClient` targeting local Docker instance
  - [x] Replace `ScraperRealClient` and update related unit tests
  - [x] Delete legacy BeautifulSoup scraper implementation
- [x] **Adopt VibeVoice TTS**
  - [x] Decided to use the OpenAI-compatible API from the VibeVoice local server rather than pulling heavy `transformers` dependencies into the main repo.

- [x] **Robust Scraper: PDF & arXiv Parsing**
  - [x] Integrate `pypdf` dependency
  - [x] Rewrite arXiv PDF URLs to HTML abstract pages for clean scraping
  - [x] Implement local PDF downloading and extraction via `pypdf` as a fallback
  - [x] Add unit and integration tests verifying PDF and arXiv scraping

- [x] **Add Algolia HN Search API Client**
  - [x] Rename `HackerNewsRealClient` → `HackerNewsFirebaseClient` (`firebase_client.py`)
  - [x] Add `HN_CLIENT` env setting (`"firebase"` | `"algolia"`)
  - [x] Implement `HackerNewsAlgoliaClient` for exact 7-day top stories
  - [x] Unit tests for `HackerNewsAlgoliaClient`
  - [x] Unit tests for `HackerNewsFirebaseClient`
- [x] **Versioned Output Directories**
  - [x] Create logic to save audio in `podcast_(week)_(year)_(iteration)` folders
  - [x] Update pipeline orchestrator
  - [x] Verified via integration tests
- [x] **Add Retry Logic to Summarizer Service**
  - [x] Implement 3-attempt retry loop in `SummarizerRealClient`
  - [x] Update unit tests to verify retry behavior and settings-based tokens
  - [x] Verified via `make check`
- [x] **Refactor Qwen3 MLX TTS Server into Standalone App**
  - [x] Move server codebase out of `src` to top-level `tts_server/` directory
  - [x] Split monolithic spike script into config, utilities, model engine, quality control, FastAPI web server, and CLI main modules
  - [x] Add comprehensive 20 unit tests with mocked MLX and librosa dependencies for portable local validation
  - [x] Original spike script retained locally during development (removed from the public tree in the open-source release cleanup)
- [x] **Automated TTS Server Lifecycle Management**
  - [x] Create server manager with health check ping
  - [x] Automatically spawn background server if offline
  - [x] Wait for server to report healthy before starting synthesis
  - [x] Ensure spawned server process is terminated cleanly upon completion
- [x] **Rich Console Progress Dashboard**
  - [x] Integrate `rich` library and implement `PipelineTracker` with live layouts
  - [x] Implement dynamic logger redirection to capture stdout logs while retaining full logging in `output/pipeline.log`
  - [x] Integrate real-time progress reporting in all pipeline stages
  - [x] Add `--dashboard` / `--no-dashboard` flags with auto TTY detection to `main.py`
  - [x] Add unit tests for the tracker and logger configuration
- [x] **Caching & Pipeline Resume Support**
  - [x] Implement SQLite-based cache and TTL mechanisms (`src/utils/cache.py`)
  - [x] Integrate caching in scraper, HN client, summarizer, scriptwriter, TTS, and compression service wrappers
  - [x] Support session tracking and resume using a `--resume` flag
  - [x] Implement safe timestamped cache database backup in `make clean`
  - [x] Implement comprehensive caching and resume unit tests (209 unit tests total)



---

## Decisions

| # | Topic | Decision |
|---|-------|----------|
| 1 | **Local LLM** | **Generic OpenAI Compatible** (e.g. LM Studio, llama.cpp) for summarization and script generation |
| 2 | **TTS** | Local model — **Qwen3-TTS** (Selected for quality, custom voice support, and MLX optimization) |
| 3 | **Podcast format** | **Single narrator** initially; extend to 2 hosts later |
| 4 | **Audio format** | **`.wav`** (Local: high quality, saved to disk), **`.mp3`** (Delivery: compressed via `audio_converter` service for Telegram) |
| 5 | **Scheduling** | **To be spiked** |
| 6 | **Story filtering** | By **score/ranking**, skip job postings; extensible filter system for future skip rules |
| 7 | **Orchestration** | **Deterministic Python pipeline**. No autonomous LLM routing or Agentic graphs. |
| 8 | **Delivery** | **Telegram Channel** via Bot API (Proposed in ADR 0003) |
