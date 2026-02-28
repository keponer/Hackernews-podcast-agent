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

### Development

The project uses a `Makefile` to standardize development tasks:

- `make venv`: Create virtual environment and install dependencies
- `make check`: Run all quality checks (lint, format, types, tests)
- `make test`: Run all tests
- `make format`: Format code with Black and Ruff
- `make lint`: Run linting checks

## Project Structure

```
src/hackernews_podcast_agent/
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
