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
│   ├── __init__.py          # Public exports
│   ├── base.py               # Shared state & utilities
│   ├── {agent_name}.py       # Individual agent implementations
│   └── nodes/                # Reusable node functions
│       └── {node_type}.py
├── tools/                    # Tool definitions
│   ├── __init__.py           # Public tool exports
│   └── {tool_category}/      # Each tool in its own directory
│       ├── __init__.py       # Tool package exports
│       ├── models.py         # Data classes and models
│       └── {tool_name}.py    # Business logic and tool implementation
├── prompts/                  # Prompt templates
│   └── {agent_name}.py
└── config/                   # Configuration management
    └── settings.py
```

### 3. Tool Organization Pattern

**Each tool should be organized in its own subdirectory with clear separation of concerns:**

```
tools/
├── __init__.py                    # Export all tools from here
└── teams/                         # Example: teams tool
    ├── __init__.py                # Export tool, models, and mappers
    ├── models.py                  # Data classes (OnlineMeeting, etc.)
    ├── mappers/                   # Mapping functions (API ↔ Domain)
    │   ├── __init__.py            # Export parsers and serializers
    │   ├── parsers.py             # Inbound mappers (API → Domain)
    │   └── serializers.py         # Outbound mappers (Domain → API)
    └── tools.py                   # Business logic (get_online_meetings, create_teams_meeting)
```

**Key Principles:**
- **One folder per tool**: Each tool gets its own subdirectory under `src/tools/`
- **Separate models from logic**: Data classes go in `models.py`, business logic in `tools.py`
- **Group mappers in subdirectory**: Keep parsers and serializers organized together in `mappers/`
- **Separate inbound from outbound mapping**: 
  - **Parsers** (`mappers/parsers.py`): Convert API responses to domain models (inbound)
  - **Serializers** (`mappers/serializers.py`): Convert domain models to API requests (outbound)
  - This separation clarifies data flow and prevents mixing concerns
- **Document mapper sources**: When creating parsers/serializers, include official API documentation links in the docstring showing where the mapped objects come from (e.g., Microsoft Graph API, REST API endpoints)
- **Clear naming**: Use `tools.py` for tool functions, not generic names like `calendar.py`
- **Clear exports**: Package `__init__.py` exports public API (models, mappers, tools)
- **Clean imports**: Users import from `src.tools`, not subdirectories
- **Organized imports**: In `__init__.py` files, group imports by type with comments (models first, then mappers, then tools). Apply the same grouping to `__all__` lists

**Example:**
```python
# tools/teams/models.py
@dataclass
class OnlineMeeting:
    id: str
    subject: str
    start_time: datetime
    end_time: datetime
    join_url: str
    # ... other fields

# tools/teams/tools.py
@tool
def get_online_meetings(...) -> list[OnlineMeeting]:
    # Business logic here
    pass

@tool
def create_teams_meeting(meeting: OnlineMeeting) -> OnlineMeeting:
    # Business logic here
    pass

# tools/teams/parsers.py (inbound: API → Domain)
def parse_meeting_from_api_response(meeting_data: dict) -> OnlineMeeting | None:
    """Parse Microsoft Graph API meeting JSON into an OnlineMeeting object.
    
    Documentation:
        OnlineMeeting resource: https://learn.microsoft.com/en-us/graph/api/resources/onlinemeeting
    
    Args:
        meeting_data: Dictionary containing meeting data from Microsoft Graph API.
        
    Returns:
        OnlineMeeting object if parsing succeeds, None otherwise.
    """
    # Parser implementation
    pass

# tools/teams/serializers.py (outbound: Domain → API)
def map_meeting_to_api_request(meeting: OnlineMeeting) -> dict:
    """Convert an OnlineMeeting object to Microsoft Graph API request format.
    
    Documentation:
        Create onlineMeeting: https://learn.microsoft.com/en-us/graph/api/application-post-onlinemeetings
    
    Args:
        meeting: OnlineMeeting object containing meeting details.
        
    Returns:
        Dictionary in the format expected by Microsoft Graph API.
    """
    # Serializer implementation
    pass

# tools/teams/__init__.py
"""Teams tool package."""

# Models
from .models import OnlineMeeting, MeetingParticipant

# Parsers (inbound)
from .parsers import parse_meeting_from_api_response

# Serializers (outbound)
from .serializers import map_meeting_to_api_request

# Tools
from .tools import get_online_meetings, create_teams_meeting

__all__ = [
    # Models
    "OnlineMeeting",
    "MeetingParticipant",
    # Parsers (inbound)
    "parse_meeting_from_api_response",
    # Serializers (outbound)
    "map_meeting_to_api_request",
    # Tools
    "get_online_meetings",
    "create_teams_meeting",
]

# tools/__init__.py
from .teams import get_online_meetings, create_teams_meeting, OnlineMeeting

__all__ = ["get_online_meetings", "create_teams_meeting", "OnlineMeeting"]
```

#### Mocking Tools for Testing and Development

**Tools that interact with external APIs should support mocking to enable testing and development without authentication or API calls.**

**Naming Convention:**
- Use `MOCK_{TOOL_CATEGORY}_TOOLS` environment variable (e.g., `MOCK_TEAMS_TOOLS`, `MOCK_CALENDAR_TOOLS`)
- Default to `false` for production behavior
- Set to `true` to enable mocking

**When to Add Mock Support:**
- ✅ Tools that require authentication (OAuth, API keys)
- ✅ Tools that call external APIs (Microsoft Graph, REST services)
- ✅ Tools used in examples or demonstrations
- ✅ Tools that may hit rate limits or cost money

**Implementation Pattern:**

```python
# tools/teams/tools.py
import os
from datetime import datetime, timedelta

def _generate_mock_meetings(max_results: int = 50) -> list[OnlineMeeting]:
    """Generate mock online meetings for testing purposes.
    
    This function creates realistic mock OnlineMeeting objects without making
    API calls. Used when MOCK_TEAMS_TOOLS environment variable is set to true.
    
    Args:
        max_results: Number of mock meetings to generate.
        
    Returns:
        List of mock OnlineMeeting objects.
    """
    # Create realistic mock data with proper structure
    mock_meetings = []
    base_time = datetime.now()
    
    # Generate varied, realistic data
    for i in range(max_results):
        meeting = OnlineMeeting(
            id=f"mock-meeting-{i+1}",
            subject=f"Team Meeting #{i+1}",
            start_time=base_time + timedelta(hours=i * 3),
            end_time=base_time + timedelta(hours=i * 3, minutes=30),
            join_url=f"https://example.com/mock/{i+1}",
            # ... populate all required and optional fields
        )
        mock_meetings.append(meeting)
    
    return mock_meetings


@tool
def get_online_meetings(max_results: int = 50) -> list[OnlineMeeting]:
    """Get online meetings from Microsoft Teams.
    
    Returns mock data if MOCK_TEAMS_TOOLS=true, otherwise calls real API.
    """
    # Validate parameters first
    if max_results < 1 or max_results > 250:
        raise ValueError("max_results must be between 1 and 250")
    
    # Check if mocking is enabled
    mock_enabled = os.getenv("MOCK_TEAMS_TOOLS", "false").lower() == "true"
    if mock_enabled:
        return _generate_mock_meetings(max_results)
    
    # Real API implementation
    access_token = _get_access_token()
    # ... make API calls ...
```

**Environment Variable Setup:**

```bash
# .env.example
# Mock settings (optional - for testing without API calls)
MOCK_TEAMS_TOOLS=false  # Set to true to use mock data instead of real Teams API calls
```

**Key Principles:**
- **Realistic mock data**: Include all fields that real data would have
- **Respect parameters**: Mock data should honor function parameters (e.g., `max_results`)
- **Vary the data**: Create diverse mock data, not identical copies
- **Document clearly**: Explain when/why to use mocking in tool docstrings
- **Default to production**: Always default to `false` (real API calls)

#### Example Agent Integration

**All new tools MUST be integrated into their corresponding example agent file with example queries.**

**Purpose:**
- Demonstrate tool usage in a realistic agent workflow
- Provide working examples for users unfamiliar with the tool
- Validate that tools work correctly with LangGraph agents
- Serve as living documentation and testing

**Requirements:**
1. **Add tool to agent's tools list**
   - Import the new tool in the example agent file (e.g., `examples/teams_agent.py`)
   - Add it to the tools list bound to the LLM

2. **Add example queries**
   - Add 2-3 example queries demonstrating the new tool
   - Queries should show different use cases or parameters
   - Use natural language that an end user would actually type
   - Group queries by category using the `QueryItem` dataclass pattern

**Example:**

```python
# examples/teams_agent.py

from src.tools import get_online_meetings, get_meeting_transcript, create_teams_meeting

def create_teams_agent(...):
    # Add new tool to the tools list
    tools = [get_online_meetings, get_meeting_transcript, create_teams_meeting]
    llm_with_tools = llm.bind_tools(tools)
    # ... rest of agent setup

# Add example queries for the new tool
QueryItem(
    "Creating Meetings",
    "Create a Teams meeting for tomorrow at 2pm titled 'Project Review' that lasts 1 hour"
),
QueryItem(
    "Creating Meetings",
    "Schedule a Teams meeting called 'Team Standup' for next Monday at 10am for 30 minutes"
),
```

**Existing Example Agents:**
- `examples/calendar_agent.py` - For Outlook calendar tools
- `examples/teams_agent.py` - For Microsoft Teams tools

### 4. Tool Design Principles

#### Use Rich Objects for Tool Inputs and Outputs

**Prefer domain objects over primitive types for tool interfaces:**

❌ **Bad**: Multiple primitive parameters and primitive return values
```python
@tool
def create_calendar_event(
    user_email: str,
    subject: str,
    start_time: str,  # String parsing required
    end_time: str,
    attendees: list[str],  # Just emails, no names
    location: str | None = None,
    is_all_day: bool = False
) -> str:  # Returns only event ID
    """Creates event and returns ID."""
    # Implementation...
    return event_id
```

✅ **Good**: Domain objects for both input and output
```python
@tool
def create_calendar_event(
    user_email: str,
    event: CalendarEvent  # Rich object with all event details
) -> CalendarEvent:  # Returns full event object
    """Creates event and returns complete event details."""
    # Implementation...
    return created_event
```

**Benefits:**

1. **Richer Information**: Return complete objects instead of just IDs or status codes
   - Agents get immediate access to all created resource details
   - No need for follow-up calls to fetch full object
   - Better context for decision-making

2. **Type Safety**: Domain objects provide compile-time type checking
   - IDEs can autocomplete fields
   - Type errors caught before runtime
   - Clear expectations for data structure

3. **Consistency**: Similar operations use similar interfaces
   - `read_calendar_event()` returns `CalendarEvent`
   - `create_calendar_event()` returns `CalendarEvent`
   - `update_calendar_event()` accepts and returns `CalendarEvent`

4. **Extensibility**: Easy to add fields without breaking API
   - Add new fields to dataclass
   - Existing code continues to work
   - No need to add more parameters

5. **Cleaner API**: Fewer parameters, clearer intent
   - Object encapsulates related data
   - Self-documenting through field names
   - Easier to understand and maintain

**When to Use Objects:**
- ✅ Complex data with multiple related fields (events, emails, documents)
- ✅ Create/read/update operations that work with entities
- ✅ When you need to return more than just success/failure

**When Primitives Are OK:**
- ✅ Simple operations with 1-2 parameters (e.g., `delete_event(event_id: str)`)
- ✅ Boolean flags or enum values
- ✅ Configuration settings

### 5. State Management
```python
from typing import Annotated, TypedDict
from langgraph.graph.message import add_messages

class AgentState(TypedDict):
    """Always document state fields."""
    messages: Annotated[list, add_messages]  # Use reducers for lists
    context: str                              # Additional context
    step_count: int                           # Track iterations
```

### 5. Node Implementation
```python
def node_function(state: AgentState) -> dict:
    """
    Nodes should:
    - Accept state as input
    - Return partial state updates (dict)
    - Handle errors gracefully
    - Be pure functions when possible
    """
    # Process state
    result = process(state["messages"])
    
    # Return only changed fields
    return {"messages": [result]}
```

### 6. Graph Construction
```python
from langgraph.graph import StateGraph, END

def create_agent() -> CompiledGraph:
    graph = StateGraph(AgentState)
    
    # Add nodes
    graph.add_node("process", process_node)
    graph.add_node("decide", decision_node)
    
    # Set entry point
    graph.set_entry_point("process")
    
    # Add edges
    graph.add_conditional_edges(
        "process",
        routing_function,
        {"continue": "decide", "end": END}
    )
    
    return graph.compile()
```

---

## Best Practices

### Error Handling
- Wrap LLM calls in try/except blocks
- Implement retry logic for transient failures
- Log errors with context for debugging
- Define fallback behaviors

### Testing
- Unit test individual nodes in isolation
- Integration test full graph execution
- Mock LLM responses for deterministic tests
- Test edge cases and error paths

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
| `make install` | Install project in editable mode with dev dependencies |
| `make lint` | Run ruff linter |
| `make format` | Format code with black |
| `make format-check` | Check formatting without modifying |
| `make type-check` | Run mypy type checking |
| `make test` | Run all tests |
| `make test-unit` | Run unit tests only |
| `make test-verbose` | Run all tests with verbose output |
| `make check` | Run all quality checks (lint + format-check + type-check) |
| `make clean` | Remove generated files and caches |
| `make docker-up` | Start memory services (PostgreSQL + ChromaDB) |
| `make docker-down` | Stop memory services |
| `make docker-logs` | Follow memory services logs |

**When to use:**
- ✅ Running tests → `make test` or `make test-unit`
- ✅ Checking code quality → `make check`
- ✅ Starting memory services → `make docker-up`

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
# Required
GOOGLE_API_KEY=           # Default LLM provider (Gemini)

# Optional - Tracing
LANGCHAIN_TRACING_V2=true
LANGCHAIN_API_KEY=
LANGCHAIN_PROJECT=

# Optional - Other providers
OPENAI_API_KEY=
ANTHROPIC_API_KEY=
```

---

## Common Patterns

### ReAct Pattern (Reasoning + Acting)
```python
def should_continue(state: AgentState) -> str:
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

### Multi-Agent Collaboration
```python
# Supervisor pattern
def supervisor_node(state: AgentState) -> dict:
    # Route to appropriate specialist agent
    next_agent = determine_next_agent(state)
    return {"next": next_agent}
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
