# HackerNews Podcast Agent

An AI-powered agent designed to curate interesting stories from HackerNews and transform them into engaging podcast content.

## Project Overview

This project uses **LangGraph** to build a robust, stateful agentic workflow. It can scrape HackerNews, analyze top stories, and generate scripts or summaries suitable for a tech-focused podcast.

## Technology Stack

- **Core**: Python 3.9+
- **Agent Orchestration**: [LangGraph](https://github.com/langchain-ai/langgraph)
- **LLM Integration**: [LangChain](https://github.com/langchain-ai/langchain)
- **LLM Providers**: Google Gemini (primary), OpenAI, Anthropic
- **Configuration**: Pydantic Settings
- **Testing**: Pytest

## Getting Started

### Prerequisites

- Python 3.9 or higher
- `pip`
- Docker (for running local services like Jina Reader)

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
   The web scraper tool requires an adapted, locally hosted version of Jina AI Reader to convert URLs to markdown.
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
├── agents/            # LangGraph agent implementations
│   └── base.py        # Shared agent state and base classes
├── tools/             # Custom tools for scraping and processing
├── prompts/           # LLM prompt templates
└── config/            # Settings and configuration
tests/                 # Comprehensive test suite
├── unit/
├── integration/
└── e2e/
```

## Contributing

1. Follow the **Agentic Development Standards** defined in the project.
2. Ensure all changes are covered by tests.
3. Run `make check` before submitting a pull request.

## License

MIT
