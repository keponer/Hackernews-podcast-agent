---
description: Standards and best practices for agentic AI development with LangGraph
---

# Agentic Development Standards

## Core Principles

### 1. Agent Architecture
- **State-First Design**: Define clear `TypedDict` states before building nodes
- **Single Responsibility**: Each node should perform one logical operation
- **Explicit Routing**: Use conditional edges with clear decision functions
- **Composability**: Design agents as reusable, composable components

### 2. Project Structure
```
src/
├── agents/
│   ├── __init__.py              # Public exports
│   ├── base.py                   # Shared state & utilities
│   ├── content_agent.py          # Fetches stories, scrapes sources, collects comments
│   ├── podcast_agent.py          # Summarizes content & generates podcast scripts
│   ├── audio_agent.py            # Converts scripts to audio via TTS
│   ├── pipeline_agent.py         # Orchestrates the full weekly pipeline
│   └── nodes/                    # Reusable node functions
│       └── {node_type}.py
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
    ├── settings.py               # Core app configuration (LLM endpoints, output dirs, etc.)
    └── {tool}_settings.py        # Tool-specific configuration (e.g. summarizer_settings.py)
```

### 3. Tool Organization Pattern

**Each tool is organized in its own subdirectory. Models use Pydantic `BaseModel` with field aliases so that API JSON is parsed automatically — no separate parsers layer needed.**

```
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
- **Pydantic models**: Use `pydantic.BaseModel` with `Field(alias=...)` to map API fields to clean domain names — no separate parsers needed
- **`model_validate()`**: Parse API dicts directly with `Story.model_validate(data)` — Pydantic handles type coercion and alias resolution automatically
- **`model_validator(mode="before")`**: Use to reject invalid items (e.g. deleted/dead HN items) before field validation
- **Document API sources**: Include official API documentation links in model docstrings
- **Separate models from logic**: Models in `models.py`, business logic in `tools.py`
- **Per-tool settings**: For tools with many configuration knobs (like summarizer sizing or scriptwriter length), use a dedicated `src/config/<tool>_settings.py` file to keep the core `settings.py` lean.
- **Clear exports**: Package `__init__.py` exports public API (models + tools)
- **Clean imports**: Users import from `src.tools`, not subdirectories
- **Organized imports**: In `__init__.py` files, group imports with comments (models first, then tools). Apply the same grouping to `__all__` lists

**Example:**
```python
# tools/hackernews/models.py
from pydantic import BaseModel, Field, model_validator, ConfigDict

class Story(BaseModel):
    """Domain model for a Hacker News story.

    Documentation:
        HN API items: https://github.com/HackerNews/API#items
    """
    model_config = ConfigDict(populate_by_name=True)

    id: int
    title: str
    url: str | None = None
    author: str | None = Field(None, alias="by")        # HN uses 'by'
    score: int | None = None
    time: int | None = None
    num_comments: int | None = Field(None, alias="descendants")  # HN uses 'descendants'
    story_type: str = Field("story", alias="type")      # HN uses 'type'
    text: str | None = None

    @model_validator(mode="before")
    @classmethod
    def reject_deleted_or_dead(cls, data: dict) -> dict:
        if data.get("deleted") or data.get("dead"):
            raise ValueError("Item is deleted or dead")
        return data

class Comment(BaseModel):
    """Domain model for a Hacker News comment.

    Documentation:
        HN API items: https://github.com/HackerNews/API#items
    """
    model_config = ConfigDict(populate_by_name=True)

    id: int
    author: str | None = Field(None, alias="by")
    text: str | None = None
    time: int | None = None
    parent_id: int | None = Field(None, alias="parent")
    children: list["Comment"] = Field(default_factory=list)

    @model_validator(mode="before")
    @classmethod
    def reject_deleted_or_dead(cls, data: dict) -> dict:
        if data.get("deleted") or data.get("dead"):
            raise ValueError("Item is deleted or dead")
        return data

# tools/hackernews/tools.py
@tool
def fetch_top_stories(count: int = 10) -> list[Story]:
    """Fetch the top N stories from Hacker News."""
    # ...
    return [Story.model_validate(item_data) for item_data in items]

@tool
def fetch_comments(story_id: int, max_depth: int = 3) -> list[Comment]:
    """Fetch the comment tree for a given story."""
    # ...
    return [Comment.model_validate(item_data) for item_data in items]

# tools/hackernews/__init__.py
"""Hacker News API tool package."""

# Models
from .models import Story, Comment

# Tools
from .tools import fetch_top_stories, fetch_story, fetch_comments

__all__ = [
    # Models
    "Story",
    "Comment",
    # Tools
    "fetch_top_stories",
    "fetch_story",
    "fetch_comments",
]

# tools/__init__.py
from .hackernews import fetch_top_stories, fetch_story, fetch_comments, Story, Comment
from .scraper import scrape_article, ArticleContent
from .summarizer import summarize_article, summarize_comments
from .scriptwriter import generate_story_script, generate_roundup_script
from .tts import generate_audio

__all__ = [
    "fetch_top_stories", "fetch_story", "fetch_comments", "Story", "Comment",
    "scrape_article", "ArticleContent",
    "summarize_article", "summarize_comments",
    "generate_story_script", "generate_roundup_script",
    "generate_audio",
]
```

#### Mocking Tools for Testing and Development

**Tools that interact with external APIs should support mocking to enable testing and development without authentication or API calls. To keep code clean, use an interface pattern with separate real and mock implementations.**

**Naming Convention:**
- Use `MOCK_{TOOL_CATEGORY}_TOOLS` environment variable (e.g., `MOCK_HACKERNEWS_TOOLS`, `MOCK_SCRAPER_TOOLS`)
- Default to `false` for production behavior
- Set to `true` to enable mocking

**When to Add Mock Support:**
- ✅ Tools that call external APIs (Hacker News API, web scraping)
- ✅ Tools used in examples or demonstrations
- ✅ Tools that call LLM endpoints (summarizer, scriptwriter, TTS)
- ✅ Tools that may hit rate limits or cost money

**Implementation Pattern (Interface + 2 Implementations):**

1. Define a base abstract class (or Protocol) for the API operations.
2. Implement a `RealClient` that hits the live API.
3. Implement a `MockClient` that generates realistic stub data.
4. Export `@tool` functions that fetch the active client and call its methods.

```python
# tools/hackernews/clients/client.py
from abc import ABC, abstractmethod
from src.tools.hackernews.models import Story, Comment

class HackerNewsClient(ABC):
    """Interface for Hacker News operations."""
    @abstractmethod
    def fetch_top_stories(self, count: int) -> list[Story]: ...
    
    @abstractmethod
    def fetch_comments(self, story_id: int, max_depth: int) -> list[Comment]: ...

def get_client() -> HackerNewsClient:
    """Factory function to get the appropriate client based on environment."""
    from src.config.settings import settings
    
    if settings.MOCK_HACKERNEWS_TOOLS:
        from src.tools.hackernews.clients.mock_client import HackerNewsMockClient
        return HackerNewsMockClient()
        
    from src.tools.hackernews.clients.real_client import HackerNewsRealClient
    return HackerNewsRealClient()

# tools/hackernews/clients/real_client.py
from src.tools.hackernews.clients.client import HackerNewsClient
from src.tools.hackernews.models import Story, Comment

class HackerNewsRealClient(HackerNewsClient):
    """Implementation that calls the live HN Firebase API."""
    def fetch_top_stories(self, count: int) -> list[Story]:
        # Real HTTP calls here...
        pass
        
    def fetch_comments(self, story_id: int, max_depth: int) -> list[Comment]:
        # Real HTTP calls here...
        pass

# tools/hackernews/clients/mock_client.py
from src.tools.hackernews.clients.client import HackerNewsClient
from src.tools.hackernews.models import Story, Comment

class HackerNewsMockClient(HackerNewsClient):
    """Implementation that returns realistic stub data for testing."""
    def fetch_top_stories(self, count: int) -> list[Story]:
        # Return generated mock lists here...
        pass
        
    def fetch_comments(self, story_id: int, max_depth: int) -> list[Comment]:
        # Return generated mock comment trees here...
        pass

# tools/hackernews/tools.py
from langchain_core.tools import tool
from src.tools.hackernews.clients.client import get_client
from src.tools.hackernews.models import Story, Comment

@tool
def fetch_top_stories(count: int = 10) -> list[Story]:
    """Fetch the top N stories from Hacker News."""
    client = get_client()
    return client.fetch_top_stories(count)

@tool
def fetch_comments(story_id: int, max_depth: int = 3) -> list[Comment]:
    """Fetch the comment tree for a given story."""
    client = get_client()
    return client.fetch_comments(story_id, max_depth)
```

**Environment Variable Setup:**

```bash
# .env.example
# Mock settings (optional - for testing without API calls)
MOCK_HACKERNEWS_TOOLS=false  # Set to true to use mock HN data
MOCK_SCRAPER_TOOLS=false     # Set to true to use mock article content
```

**Key Principles:**
- **Separation of concerns**: Real HTTP logic, mock generation, and LangGraph `@tool` decoration are separated
- **Realistic mock data**: Include all fields that real data would have
- **Respect parameters**: Mock data should honor function parameters (e.g., `count`)
- **Document clearly**: Explain when/why to use mocking in tool docstrings
- **Default to production**: Always default to `false` (real API calls)

#### Agent Integration

**All new tools MUST be integrated into the appropriate agent that uses them.**

**Purpose:**
- Ensure tools are properly wired into the pipeline
- Validate that tools work correctly within their LangGraph agent
- Serve as living documentation

**Requirements:**
1. **Add tool to the correct agent**
   - Import the new tool in the corresponding agent file
   - Add it to the agent's graph nodes or tool list

2. **Test the integration**
   - Add unit tests for the new tool's node
   - Add integration tests validating tool → agent → pipeline flow

**Example:**

```python
# src/agents/content_agent.py

from src.tools import fetch_top_stories, fetch_comments, scrape_article

def create_content_agent(...):
    # Wire data collection tools into the agent graph
    tools = [fetch_top_stories, fetch_comments, scrape_article]
    llm_with_tools = llm.bind_tools(tools)
    # ... rest of agent setup
```

**Project Agents:**
- `src/agents/content_agent.py` — Uses `hackernews/` and `scraper/` tools
- `src/agents/podcast_agent.py` — Uses `summarizer/` and `scriptwriter/` tools
- `src/agents/audio_agent.py` — Uses `tts/` tool
- `src/agents/pipeline_agent.py` — Orchestrates all sub-agents

### 4. Tool Design Principles

#### Use Rich Objects for Tool Inputs and Outputs

**Prefer domain objects over primitive types for tool interfaces:**

❌ **Bad**: Multiple primitive parameters and primitive return values
```python
@tool
def fetch_story(
    story_id: int,
) -> dict:  # Returns raw dict — no structure, no type safety
    """Fetches story and returns raw data."""
    # Implementation...
    return raw_data
```

✅ **Good**: Domain objects for both input and output
```python
@tool
def fetch_story(
    story_id: int,
) -> Story:  # Returns full Story object
    """Fetches story and returns complete story details."""
    # Implementation...
    return story
```

**Benefits:**

1. **Richer Information**: Return complete objects instead of just IDs or raw dicts
   - Agents get immediate access to all story/script/audio details
   - No need for follow-up calls to fetch full object
   - Better context for decision-making

2. **Type Safety**: Domain objects provide compile-time type checking
   - IDEs can autocomplete fields
   - Type errors caught before runtime
   - Clear expectations for data structure

3. **Consistency**: Similar operations use similar interfaces
   - `fetch_top_stories()` returns `list[Story]`
   - `scrape_article()` returns `ArticleContent`
   - `generate_story_script()` returns `PodcastScript`

4. **Extensibility**: Easy to add fields without breaking API
   - Add new fields to dataclass
   - Existing code continues to work
   - No need to add more parameters

5. **Cleaner API**: Fewer parameters, clearer intent
   - Object encapsulates related data
   - Self-documenting through field names
   - Easier to understand and maintain

**When to Use Objects:**
- ✅ Complex data with multiple related fields (stories, scripts, audio files)
- ✅ Data flowing through the pipeline between agents
- ✅ When you need to return more than just success/failure

**When Primitives Are OK:**
- ✅ Simple operations with 1-2 parameters (e.g., `fetch_story(story_id: int)`)
- ✅ Boolean flags or enum values
- ✅ Configuration settings

### 5. State Management
```python
from typing import Annotated, TypedDict
from langgraph.graph.message import add_messages
from src.tools.hackernews import Story, Comment
from src.tools.scraper import ArticleContent
from src.tools.scriptwriter import PodcastScript
from src.tools.tts import AudioFile

class PipelineState(TypedDict):
    """State for the full weekly podcast pipeline."""
    messages: Annotated[list, add_messages]  # Use reducers for lists
    stories: list[Story]                      # Top 10 HN stories
    articles: list[ArticleContent]            # Scraped article content
    comments: dict[int, list[Comment]]        # Comments keyed by story ID
    scripts: list[PodcastScript]              # Generated podcast scripts (10 per-story + 1 roundup)
    audio_files: list[AudioFile]              # Generated audio files
    step_count: int                           # Track iterations
```

### 6. Node Implementation
```python
def fetch_stories_node(state: PipelineState) -> dict:
    """
    Nodes should:
    - Accept state as input
    - Return partial state updates (dict)
    - Handle errors gracefully
    - Be pure functions when possible
    """
    stories = fetch_top_stories(count=10)
    # Filter out job postings
    stories = [s for s in stories if s.story_type != "job"]
    
    # Return only changed fields
    return {"stories": stories}
```

### 7. Graph Construction
```python
from langgraph.graph import StateGraph, END

def create_content_agent() -> CompiledGraph:
    graph = StateGraph(ContentState)
    
    # Add nodes
    graph.add_node("fetch_stories", fetch_stories_node)
    graph.add_node("scrape_articles", scrape_articles_node)
    graph.add_node("fetch_comments", fetch_comments_node)
    
    # Set entry point
    graph.set_entry_point("fetch_stories")
    
    # Add edges
    graph.add_edge("fetch_stories", "scrape_articles")
    graph.add_edge("scrape_articles", "fetch_comments")
    graph.add_edge("fetch_comments", END)
    
    return graph.compile()
```

---

## Best Practices

### Error Handling
- Wrap LLM calls in try/except blocks
- Implement retry logic for transient failures
- Log errors with context for debugging
- Define fallback behaviors

### Logging and Traceability
- **MANDATORY**: Use the centralized logger for all modules to ensure consistent formatting and log levels.
- Never use `print()` or `import logging; logging.getLogger(__name__)` directly in feature code.
- Import standard logger: `from src.utils.logger import get_logger`
- Initialize at module level: `logger = get_logger(__name__)`
- **LEVELS**: Avoid using `logger.debug` for routine operational events (like tool entry/exit or returning mock data). Use `logger.info` by default. Use `warning` or `error` for disruptions.
- This allows adjusting verbosity globally via the `LOG_LEVEL` environment variable while ensuring `INFO` provides a clear audit trail.

### Testing
- Unit test individual nodes in isolation
- Integration test full graph execution
- Mock LLM responses for deterministic tests
- Test edge cases and error paths

#### Integration Testing Tools
- **Location**: Place integration tests in `tests/integration/tools/<tool_name>/`.
- **Annotation**: Use `@pytest.mark.integration` to denote an integration test that hits external/live APIs.
- **Enforcing Real API Usage**: Tools often have a mock client toggle. Ensure mock behavior is explicitly disabled and the real API is hit by doing an `autouse=True` fixture in the test file that patches `os.environ` and the `settings` object instance. **Integration tests should exclusively test real APIs and never include test cases for mock clients.**
- **Execution**: Run all integration tests via the `make test-integration` command.

### Observability
- Use LangSmith for tracing (set `LANGCHAIN_TRACING_V2=true`)
- Add meaningful node names for debugging
- Log state transitions for complex flows
- Track token usage and latency

### Performance
- Minimize LLM calls when possible
- Use streaming for long responses
- Cache repeated operations
- Set appropriate timeouts

### Makefile

**The project uses a `Makefile` to standardize common development commands.** Always prefer `make` targets over running tools directly.

| Target | Description |
|--------|-------------|
| `make help` | Show all available targets (default) |
| `make venv` | Create virtual environment and install dependencies |
| `make lint` | Run ruff linter |
| `make format` | Format code with black |
| `make format-check` | Check formatting without modifying |
| `make type-check` | Run mypy type checking |
| `make test` | Run all tests |
| `make test-unit` | Run unit tests only |
| `make test-integration` | Run integration tests |
| `make test-verbose` | Run all tests with verbose output |
| `make check` | Run all quality checks (lint + format-check + type-check + test) |
| `make clean` | Remove generated files and caches |

**When to use:**
- ✅ Running tests → `make test` or `make test-unit`
- ✅ Checking code quality → `make check`

> [!IMPORTANT]
> **Before every commit**, you MUST run the following commands and ensure they pass:
> 1. `make check` — run all quality checks (lint + format-check + type-check)
> 2. `make test` — ensure no tests are broken

---

## Code Style

### Naming Conventions
- **Agents**: `create_{name}_agent()` factory functions
- **Nodes**: `{action}_node()` descriptive names
- **States**: `{Agent}State` with TypedDict
- **Tools**: `@tool` decorated with clear docstrings

### Documentation
- Docstrings for all public functions
- Type hints for all parameters and returns
- Comments explaining non-obvious logic
- README for each major component

### Environment Variables
```bash
# Required — Local LLM (Qwen3.5 via llama.cpp)
LLAMA_CPP_ENDPOINT=http://localhost:8080  # llama.cpp server URL

# Required — TTS (to be decided after spike)
TTS_ENDPOINT=                             # TTS model endpoint

# Application Settings
TOP_STORIES_COUNT=10                      # Number of HN stories to process
OUTPUT_DIR=./output                       # Where generated audio files are saved
LOG_LEVEL=INFO

# Optional - Tracing
LANGCHAIN_TRACING_V2=true
LANGCHAIN_API_KEY=
LANGCHAIN_PROJECT=hackernews-podcast-agent

# Mock settings (for testing without external calls)
MOCK_HACKERNEWS_TOOLS=false
MOCK_SCRAPER_TOOLS=false
MOCK_SUMMARIZER_TOOLS=false

# Tool-specific Sizing (in summarizer_settings.py)
SUMMARY_ARTICLE_MIN_WORDS=150
SUMMARY_ARTICLE_MAX_WORDS=250
# ... etc
```

---

## Common Patterns

### ReAct Pattern (Reasoning + Acting)
```python
def should_continue(state: PipelineState) -> str:
    last_message = state["messages"][-1]
    if hasattr(last_message, "tool_calls") and last_message.tool_calls:
        return "tools"
    return END

graph.add_conditional_edges("agent", should_continue)
```

### Human-in-the-Loop
```python
from langgraph.checkpoint.memory import MemorySaver

checkpointer = MemorySaver()
graph = graph.compile(checkpointer=checkpointer, interrupt_before=["sensitive_action"])
```

### Multi-Agent Pipeline (This Project's Pattern)
```python
# Pipeline orchestrator — chains sub-agents sequentially
def create_pipeline_agent() -> CompiledGraph:
    graph = StateGraph(PipelineState)
    
    graph.add_node("collect_content", content_agent_node)   # Fetch stories + scrape + comments
    graph.add_node("generate_podcasts", podcast_agent_node)  # Summarize + generate scripts
    graph.add_node("generate_audio", audio_agent_node)       # TTS conversion
    
    graph.set_entry_point("collect_content")
    graph.add_edge("collect_content", "generate_podcasts")
    graph.add_edge("generate_podcasts", "generate_audio")
    graph.add_edge("generate_audio", END)
    
    return graph.compile()
```

---

## Checklist for New Agents

- [ ] Define clear state schema with TypedDict
- [ ] Implement nodes as pure functions
- [ ] Add proper error handling
- [ ] Write unit tests for nodes
- [ ] Add integration tests for full flow
- [ ] Document public APIs
- [ ] Configure environment variables
- [ ] Enable tracing for debugging
