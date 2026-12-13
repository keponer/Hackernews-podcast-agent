# HackerNews Podcast Agent

An AI-powered agent designed to curate interesting stories from HackerNews and transform them into engaging podcast content.

## Project Overview

This project uses a **deterministic Python pipeline** to orchestrate the podcast generation process. It scrapes HackerNews-linked articles, analyzes top stories with a local LLM, generates podcast scripts, synthesizes audio with a local text-to-speech server, and can deliver episodes to a Telegram channel. See [docs/architecture/overview.md](docs/architecture/overview.md) for the full design and [docs/roadmap.md](docs/roadmap.md) for planned work.

## Technology Stack

- **Core**: Python 3.10+
- **Orchestration**: Deterministic Python Pipeline
- **LLM Integration**: LangChain (Structured Output)
- **LLM Providers**: Local LLM (Qwen 2.5/3.5, etc.) via OpenAI-compatible API
- **TTS**: Bundled local OpenAI-compatible server in [`tts_server/`](tts_server/README.md) (Qwen3-TTS via MLX on Apple Silicon), or any compatible endpoint
- **Configuration**: Pydantic Settings
- **Testing**: Pytest

## Getting Started

### Prerequisites

- Python 3.10 or higher
- [`uv`](https://docs.astral.sh/uv/) (environment/dependency management)
- Docker (for running the local Jina AI Reader service)
- **FFmpeg** (required by the `audio_converter` service to compress WAV files into MP3)

### Installation

1. **Clone the repository**:
   ```bash
   git clone https://github.com/keponer/Hackernews-podcast-agent.git
   cd Hackernews-podcast-agent
   ```

2. **Set up the environment** (creates `.venv` from `uv.lock`):
   ```bash
   make venv        # or: uv sync --extra dev
   ```

3. **Configure environment variables**:
   ```bash
   cp .env.example .env
   # Edit .env with your API keys
   ```

4. **Start the Jina AI Reader service**:
   The web scraper converts article URLs to markdown via a locally hosted Jina AI Reader-compatible service. The image below is pinned by digest; bind it to loopback only:
   ```bash
   mkdir -p reader-storage
   docker run -d -p 127.0.0.1:3000:3000 -v "$PWD/reader-storage:/app/local-storage" \
     --name reader-container \
     ghcr.io/intergalacticalvariable/reader@sha256:1860898a857a2655b3d4c9334f64bc9acb736d854fac488a1fcc81bb284a5b5f
   ```

5. **Local LLM setup**:
   Configure an OpenAI-compatible endpoint in your `.env` file. You can serve one with [LM Studio](https://lmstudio.ai/) or [llama.cpp](https://github.com/ggerganov/llama.cpp) on localhost.

   Example configuration using LM Studio (running locally on port 1234):
   ```bash
   LOCAL_LLM_API_BASE=http://localhost:1234/v1
   LOCAL_LLM_API_KEY=lm-studio
   LOCAL_LLM_MODEL=local-model
   ```

6. **TTS setup**:
   The bundled [`tts_server/`](tts_server/README.md) exposes an OpenAI-compatible speech endpoint (Qwen3-TTS via MLX, macOS/Apple Silicon). Follow its README to download the model weights and start the server, then point `TTS_ENDPOINT`/`TTS_VOICE` in `.env` at it. Any other OpenAI-compatible TTS endpoint works too — see [docs/setup_vibevoice.md](docs/setup_vibevoice.md) for the VibeVoice alternative.

7. **Telegram delivery (optional)**:
   Set `ENABLE_TELEGRAM_DELIVERY=true` in `.env`, create a bot via [@BotFather](https://t.me/BotFather), add it as an administrator to your channel, and set `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHANNEL_ID` (a public `@channel_username` or the numeric ID for private channels). Details: [docs/architecture/decisions/0003-telegram-delivery-channel.md](docs/architecture/decisions/0003-telegram-delivery-channel.md).

### Running the Pipeline

Once `.env` is configured and the reader, LLM, and TTS services are available, run:

```bash
make run
```

Or use the CLI script directly to customize the number of stories processed:

```bash
uv run python -m src.main --stories 5
```

Generated episodes, logs, and the SQLite resume cache live under `output/` (gitignored).

### Console Progress Dashboard

By default, running the pipeline from an interactive terminal activates a live-updating progress dashboard (powered by the `rich` library). It tracks each story's status through all pipeline phases:

* **Scrape / Comments**: status of URL scraping and fetching HackerNews comments.
* **Summary / Script**: article and comments summarization status, along with dialogue turn and word count.
* **Audio (TTS)**: TTS synthesis status, with file size and estimated duration.
* **MP3 & Deliver**: MP3 compression ratio and Telegram upload delivery status.

Customizing the dashboard:

* Explicitly enabled: `uv run python -m src.main --dashboard`
* Disabled (standard scrolling logs): `uv run python -m src.main --no-dashboard`

#### Persistent Logs

Even with the dashboard active, full raw logs are preserved at `output/pipeline.log`.

### Troubleshooting

- **Audio conversion fails**: ensure `ffmpeg` is installed and on your `PATH`.
- **Connection refused on ports 8000/1234/3000**: the TTS server, local LLM, and Jina Reader must each be running before the pipeline starts.
- **TTS model not found**: set `TTS_SERVER_MODEL_PATH` (see [`tts_server/README.md`](tts_server/README.md)) to your local Qwen3-TTS MLX weights folder.
- **Secret leakage**: never commit `.env` — it holds your Telegram bot token. It is gitignored, and a gitleaks pre-commit hook is provided (see `CONTRIBUTING.md`).

## Development

The project uses a `Makefile` to standardize development tasks:

- `make venv`: Sync the main environment with uv (including dev extras)
- `make sync-tts`: Sync the `tts_server` environment with uv
- `make check`: Run all quality checks (lint, format-check, types, unit tests)
- `make test`: Run all tests
- `make test-tts`: Run the `tts_server` test suite
- `make format`: Format code with Black and Ruff
- `make lint`: Run linting checks

See [CONTRIBUTING.md](CONTRIBUTING.md) for the full contributor guide.

## Project Structure

```
src/
├── services/           # Decoupled services for scraping and processing
├── pipeline/           # Deterministic pipeline stages (Stage 1-4)
├── prompts/            # LLM prompt templates
├── config/             # Settings and configuration
└── utils/              # Logging, caching, serialization helpers
tts_server/             # Bundled local OpenAI-compatible TTS server (MLX)
scripts/                # Fixture-generation utilities
tests/                  # Test suite (unit / integration / functional / e2e)
docs/                   # Architecture, ADRs, setup guides, roadmap
```

## Contributing

Contributions are welcome — please read [CONTRIBUTING.md](CONTRIBUTING.md) first, and run `make check` before submitting a pull request.

## Security

Please report vulnerabilities privately as described in [SECURITY.md](SECURITY.md). Note this is a local-first tool: the bundled TTS server is unauthenticated and intended for loopback use only.

## License

MIT — see [LICENSE](LICENSE).
