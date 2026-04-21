---
description: Standards and best practices for deterministic pipeline development
---

# Pipeline Development Standards

## 0. Development Environment

> [!IMPORTANT]
> **All development operations MUST be performed within the project's virtual environment.**
>
> Before running any Python command, test, or `make` target, you MUST ensure the virtual environment is active:
> ```bash
> source .venv/bin/activate
> ```
> If the environment is not active, Python commands might fail or use system packages instead of project dependencies.

## Core Principles

### 1. Pipeline Architecture
- **Deterministic Flow**: The application must execute in a strictly defined, predictable sequence.
- **Single Responsibility**: Each pipeline step should perform one logical operation (e.g., fetch, summarize, synthesize).
- **Explicit Hand-offs**: Data must be passed explicitly between steps using strongly typed models.
- **Fail Fast**: If a critical step fails and retries are exhausted, the pipeline should gracefully skip the affected item or halt entirely, never guessing via autonomous LLM loops.

### 2. Project Structure
```text
src/
├── pipeline/
│   ├── __init__.py               # Public exports
│   ├── orchestrator.py           # Main sequential pipeline runner
│   ├── content_step.py           # Fetches stories, scrapes sources
│   ├── podcast_step.py           # Summarizes content & generates scripts
│   └── audio_step.py             # Converts scripts to audio
├── tools/
│   ├── __init__.py               # Public tool exports
│   ├── hackernews/               # HN API integration
│   ├── scraper/                  # Article content extraction
│   ├── summarizer/               # LLM-powered summarization
│   ├── scriptwriter/             # Podcast dialog generation
│   └── tts/                      # Text-to-speech audio generation
├── prompts/
│   ├── summarizer.py             # Summarization prompt templates
│   └── scriptwriter.py           # Podcast script prompt templates
└── config/
    ├── settings.py               # Core app configuration (LLM endpoints, output dirs)
    └── {tool}_settings.py        # Tool-specific configuration
```

### 3. Tool Organization Pattern

**Each tool is organized in its own subdirectory. Models use Pydantic `BaseModel` with field aliases so that API JSON is parsed automatically.**

```python
tools/
├── __init__.py                    # Export all tools from here
└── hackernews/                    # Example: Hacker News API tool
    ├── __init__.py                # Export models and tools
    ├── models.py                  # Pydantic models (Story, Comment, etc.)
    ├── clients/                   # API clients (Interfaces + Implementations)
    │   ├── __init__.py
    │   ├── client.py              # Base interface and factory get_client()
    │   ├── real_client.py         # Live API implementation
    │   └── mock_client.py         # Stub implementation for testing
    └── tools.py                   # Business logic (fetch_top_stories, fetch_comments)
```

**Key Principles:**
- **One folder per tool**: Each tool gets its own subdirectory under `src/tools/`
- **Pydantic models**: Use `pydantic.BaseModel` with `Field(alias=...)` to map API fields to clean domain names.
- **`model_validate()`**: Parse API dicts directly with `Story.model_validate(data)`.
- **`model_validator(mode="before")`**: Use to reject invalid items before field validation.
- **Per-tool settings**: For tools with many configuration knobs, use a dedicated `src/config/<tool>_settings.py` file to keep the core `settings.py` lean.

#### Mocking Tools for Testing and Development

**Tools that interact with external APIs should support mocking to enable testing and development without authentication or API calls. To keep code clean, use an interface pattern with separate real and mock implementations.**

**Environment Variable Setup:**
```bash
MOCK_HACKERNEWS_TOOLS=false  # Set to true to use mock HN data
MOCK_SCRAPER_TOOLS=false     # Set to true to use mock article content
```

**Implementation Pattern:**
1. Define a base abstract class (or Protocol) for the API operations.
2. Implement a `RealClient` that hits the live API.
3. Implement a `MockClient` that generates realistic stub data.
4. Export functions that fetch the active client and call its methods.

### 4. Tool Design Principles

#### Use Rich Objects for Tool Inputs and Outputs

**Prefer domain objects over primitive types for tool interfaces:**

❌ **Bad**: Multiple primitive parameters and primitive return values
```python
def fetch_story(story_id: int) -> dict:  
    # Returns raw dict — no structure, no type safety
    return raw_data
```

✅ **Good**: Domain objects for both input and output
```python
def fetch_story(story_id: int) -> Story:  
    # Returns complete Story object
    return story
```

**Benefits:**
1. **Richer Information**: Return complete objects instead of just IDs or raw dicts.
2. **Type Safety**: Domain objects provide compile-time type checking.
3. **Consistency**: Similar operations use similar interfaces.
4. **Extensibility**: Easy to add fields without breaking API.

---

## Best Practices

### Step Implementation & State Passing

Instead of a monolithic state dictionary managed by a Graph engine, explicitly pass immutable or cleanly scoped data structures between functional steps.

```python
def content_step(count: int) -> list[ArticleContent]:
    """
    Steps should:
    - Accept strictly typed parameters
    - Return populated domain models
    - Handle domain-specific errors gracefully (skipping where applicable)
    - Not mutate global state
    """
    stories = fetch_top_stories(count)
    valid_articles = []
    
    for story in stories:
        try:
            article = scrape_article(story.url)
            valid_articles.append(article)
        except ScrapeError as e:
            logger.warning(f"Skipping story {story.id}: {e}")
            continue
            
    return valid_articles
```

### Error Handling
- Wrap LLM and API calls in `try/except` blocks
- Use `tenacity` or custom retry decorators for handling transient HTTP failures (e.g., 502 Bad Gateway).
- Log errors with rich context.
- Define strict fallback behaviors: If an article is unreadable, skip it. Don't route to an LLM to guess the content.

### Logging and Traceability
- **MANDATORY**: Use the centralized logger for all modules to ensure consistent formatting and log levels.
- Import standard logger: `from src.utils.logger import get_logger`
- Initialize at module level: `logger = get_logger(__name__)`
- Avoid `logger.debug` for routine events. Use `logger.info` by default. Use `warning` or `error` for disruptions.

### Testing
- Unit test individual functions in isolation.
- Integration test full pipeline step execution.
- Mock LLM responses for deterministic tests using the client interface pattern.
- Place integration tests in `tests/integration/tools/<tool_name>/`.
- Use an `autouse=True` fixture in integration test files to explicitly patch `MOCK_*=false` to enforce real API usage in integration suites.

### Makefile

**The project uses a `Makefile` to standardize common development commands.** Always prefer `make` targets over running tools directly.

| Target | Description |
|--------|-------------|
| `make lint` | Run ruff linter |
| `make format-check` | Check formatting without modifying |
| `make type-check` | Run mypy type checking |
| `make test` | Run all tests |
| `make test-unit` | Run unit tests only |
| `make test-integration` | Run integration tests |
| `make check` | Run all quality checks (lint + format-check + type-check + test) |

> [!IMPORTANT]
> **Before every commit**, you MUST run `make check` and `make test`.

---

## Pipeline Orchestrator Pattern

Because we explicitly omit black-box routing frameworks, the main pipeline should look like a highly readable, top-to-bottom script.

```python
# src/pipeline/orchestrator.py
from src.pipeline.content_step import collect_content
from src.pipeline.podcast_step import generate_podcasts
from src.pipeline.audio_step import generate_audio
from src.utils.logger import get_logger

logger = get_logger(__name__)

def run_weekly_pipeline(story_count: int = 10) -> None:
    """Executes the deterministic weekly podcast generation pipeline."""
    
    logger.info("Starting weekly HackerNews Podcast Pipeline...")
    
    # 1. Content Collection
    logger.info("Phase 1: Collecting Content")
    content_data = collect_content(story_count)
    if not content_data:
        logger.error("No content collected. Halting pipeline.")
        return
        
    # 2. Podcast Generation
    logger.info("Phase 2: Generating Podcast Scripts")
    podcast_scripts = generate_podcasts(content_data)
    
    # 3. Audio Generation
    logger.info("Phase 3: Synthesizing Audio")
    audio_files = generate_audio(podcast_scripts)
    
    logger.info(f"Pipeline complete! Generated {len(audio_files)} podcast episodes.")
```

## Checklist for Pipeline Steps

- [ ] Define inputs and outputs using strict Pydantic models.
- [ ] Implement steps as stateless functions.
- [ ] Add strict `try/except` bounds to prevent a single story from crashing the weekly run.
- [ ] Write unit tests masking external dependencies.
- [ ] Document public API signatures precisely.
- [ ] Rely on top-level `orchestrator.py` for control flow, keeping step functions focused solely on data transformation.
