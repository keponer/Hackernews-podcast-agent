# HackerNews Podcast Agent

An AI-powered agent designed to curate interesting stories from HackerNews and transform them into engaging podcast content.

## Project Overview

This project uses a **deterministic Python pipeline** to orchestrate the podcast generation process. It can scrape HackerNews, analyze top stories, and generate scripts or summaries suitable for a tech-focused podcast.

## Technology Stack

- **Core**: Python 3.9+
- **Orchestration**: Deterministic Python Pipeline
- **LLM Integration**: LangChain (Structured Output)
- **LLM Providers**: Local LLM (Qwen 2.5/3.5, etc.) via OpenAI-compatible API
- **Configuration**: Pydantic Settings
- **Testing**: Pytest

## Getting Started

### Prerequisites

- Python 3.9 or higher
- `pip`
- Docker (for running local services like Jina Reader)
- **FFmpeg** (required for the `audio_converter` service to compress WAV files into MP3)

### Installation

1. **Clone the repository**:
   ```bash
   git clone <repository-url>
   cd hackernews-podcast-agent
   ```

2. **Set up the virtual environment**:
   ```bash
   make venv
   ```

3. **Configure environment variables**:
   ```bash
   cp .env.example .env
   # Edit .env with your API keys
   ```

4. **Start the Jina AI Reader service**:
   The web scraper service requires an adapted, locally hosted version of Jina AI Reader to convert URLs to markdown.
   ```bash
   docker run -d -p 3000:3000 -v /tmp:/app/local-storage --name reader-container ghcr.io/intergalacticalvariable/reader:latest
   ```

5. **Local LLM setup**:
   To use the local summarization capabilities, configure an OpenAI-compatible endpoint in your `.env` file. You can start a server with [LM Studio](https://lmstudio.ai/) or [llama.cpp](https://github.com/ggerganov/llama.cpp) on localhost.
   
   Example configuration using LM Studio (running locally on port 1234):
   ```bash
   LOCAL_LLM_API_BASE=http://localhost:1234/v1
   LOCAL_LLM_API_KEY=lm-studio
   LOCAL_LLM_MODEL=local-model
   ```

### Running the Pipeline

Once you have set up the `.env` file and both Jina AI Reader and Local LLM are available, you can start the podcast generation pipeline by running:

```bash
make run
```

Alternatively, you can run the CLI script directly to customize the number of stories processed:
```bash
python -m src.main --stories 5
```

### Console Progress Dashboard

By default, running the pipeline from an interactive terminal activates a beautiful, live-updating progress dashboard (powered by the `rich` library). It tracks each story's status through all pipeline phases:
* **Scrape / Comments**: Status of URL scraping and fetching HackerNews comments.
* **Summary / Script**: Article and comments summarization status, along with the dialogue turn and word count.
* **Audio (TTS)**: TTS synthesis audio status, with file size and estimated duration.
* **MP3 & Deliver**: MP3 compression ratio and Telegram upload delivery status.

#### Customizing the Dashboard
* Run with the dashboard explicitly enabled:
  ```bash
  python -m src.main --dashboard
  ```
* Run with the dashboard disabled (showing standard scrolling logs):
  ```bash
  python -m src.main --no-dashboard
  ```

#### Persistent Logs
Even with the dashboard active, the full raw logs (including detailed `DEBUG` and `INFO` outputs) are preserved in a local file at:
`output/pipeline.log`

### Development

The project uses a `Makefile` to standardize development tasks:

- `make venv`: Create virtual environment and install dependencies
- `make check`: Run all quality checks (lint, format, types, tests)
- `make test`: Run all tests
- `make format`: Format code with Black and Ruff
- `make lint`: Run linting checks

## Project Structure

```
src/
├── services/           # Decoupled services for scraping and processing
├── pipeline/           # Deterministic pipeline stages (Stage 1-4)
├── prompts/            # LLM prompt templates
└── config/             # Settings and configuration
tests/                  # Comprehensive test suite
├── unit/
├── integration/
└── e2e/
```

## Contributing

1. Follow the **Service-Based Development Standards** defined in the project.
2. Ensure all changes are covered by tests.
3. Run `make check` before submitting a pull request.

## License

MIT
