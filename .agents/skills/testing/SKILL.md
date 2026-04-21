---
description: Comprehensive guide for testing LangGraph agents with Python standards
---

# Testing Standards for Agentic Development

## Core Testing Principles

### 1. Test Pyramid for Agents
- **Unit Tests (70%)**: Test individual nodes, tools, and utility functions in isolation
- **Integration Tests (20%)**: Test graph execution with mocked LLM responses
- **End-to-End Tests (10%)**: Test full agent workflows with real or sandboxed APIs

### 2. Testing Philosophy
- **Deterministic by Default**: Mock LLM responses for predictable tests
- **State-Driven**: Test state transformations, not implementation details
- **Fast Feedback**: Unit tests should run in milliseconds
- **Real-World Coverage**: Include edge cases and error scenarios

### 3. Test Verification Requirement

> [!IMPORTANT]
> **All unit tests MUST be run after any code change before committing.**

After making changes to any production code (agents, tools, nodes, state management, etc.), you MUST:

1. **Activate the virtual environment**: `source .venv/bin/activate`
2. **Run all relevant unit tests** to ensure no regressions
3. **Verify all tests pass** before committing changes
4. **Add new tests** for new functionality before committing

**Command to run all tests:**
```bash
pytest tests/unit/ -v
```

**Command to run specific test file:**
```bash
pytest tests/unit/tools/teams/test_tools.py -v
```

**Why this matters:**
- Catches regressions immediately before they reach the repository
- Ensures changes don't break existing functionality
- Validates that new code integrates properly with existing code
- Maintains code quality and reliability

---

## Project Structure

**Tests should mirror the source directory structure for easier discovery and navigation.**

```
src/                              tests/
├── agents/                       ├── __init__.py
│   ├── __init__.py               ├── conftest.py              # Shared fixtures
│   ├── base.py                   ├── unit/
│   └── simple_agent.py           │   ├── __init__.py
└── tools/                        │   ├── agents/
    ├── __init__.py               │   │   ├── test_base.py
    └── calendar/                 │   │   └── test_simple_agent.py
        ├── __init__.py           │   └── tools/
        ├── models.py             │       └── calendar/
        └── calendar.py           │           ├── __init__.py
                                  │           └── test_calendar.py
                                  ├── integration/
                                  │   ├── test_agent_flow.py   # Full graph execution
                                  │   └── test_routing.py      # Conditional edge logic
                                  └── e2e/
                                      └── test_scenarios.py    # End-to-end workflows
```

**Key Principles:**
- **Mirror Structure**: Test paths mirror source paths (e.g., `src/tools/calendar/` → `tests/unit/tools/calendar/`)
- **Naming Convention**: Test files named `test_{module_name}.py` (e.g., `calendar.py` → `test_calendar.py`)
- **Easy Discovery**: Instantly find tests by matching the source structure

---

## Unit Testing Nodes

### Basic Node Test Pattern
```python
import pytest
from src.agents.my_agent import process_node, AgentState

def test_process_node_basic():
    """Test node with minimal valid state."""
    # Arrange
    state = AgentState(
        messages=[("user", "test input")],
        context="",
        step_count=0
    )
    
    # Act
    result = process_node(state)
    
    # Assert
    assert "messages" in result
    assert len(result["messages"]) == 1
    assert result["messages"][0].content  # Non-empty response

def test_process_node_increments_steps():
    """Test that node updates step counter."""
    state = AgentState(
        messages=[("user", "hello")],
        step_count=5
    )
    
    result = process_node(state)
    
    assert result.get("step_count") == 6
```

### Testing Nodes with LLM Calls
```python
from unittest.mock import Mock, patch
from langchain_core.messages import AIMessage

@patch('src.agents.my_agent.llm')
def test_agent_node_with_mocked_llm(mock_llm):
    """Test node that calls LLM with mocked response."""
    # Arrange
    mock_response = AIMessage(content="Mocked AI response")
    mock_llm.invoke.return_value = mock_response
    
    state = AgentState(messages=[("user", "test")])
    
    # Act
    result = agent_node(state)
    
    # Assert
    mock_llm.invoke.assert_called_once()
    assert result["messages"][0] == mock_response
```

---

## Integration Testing Graphs

### Testing Full Graph Execution
```python
import pytest
from src.agents.my_agent import create_my_agent

@pytest.fixture
def agent():
    """Create agent instance for testing."""
    return create_my_agent(temperature=0.0)

def test_agent_full_flow(agent, mocker):
    """Test complete agent execution with mocked LLM."""
    # Mock the LLM to return deterministic response
    mock_response = AIMessage(content="Test response")
    mocker.patch.object(
        agent.nodes["agent"].func.__globals__["llm"],
        "invoke",
        return_value=mock_response
    )
    
    # Invoke agent
    result = agent.invoke({
        "messages": [("user", "test query")]
    })
    
    # Assertions
    assert "messages" in result
    assert len(result["messages"]) == 2  # User + AI
    assert result["messages"][-1].content == "Test response"

def test_agent_preserves_message_history(agent):
    """Test that agent maintains conversation context."""
    initial_state = {
        "messages": [
            ("user", "first message"),
            ("assistant", "first response"),
            ("user", "second message")
        ]
    }
    
    result = agent.invoke(initial_state)
    
    # Should preserve all previous messages
    assert len(result["messages"]) >= 3
```

---

## Testing Conditional Routing

### Testing Routing Functions
```python
from src.agents.my_agent import should_continue, AgentState
from langchain_core.messages import AIMessage, ToolMessage

def test_routing_continues_with_tool_calls():
    """Test that routing directs to tools when tool calls present."""
    message_with_tools = AIMessage(
        content="",
        tool_calls=[{"name": "search", "args": {"query": "test"}}]
    )
    
    state = AgentState(messages=[message_with_tools])
    
    result = should_continue(state)
    
    assert result == "tools"

def test_routing_ends_without_tool_calls():
    """Test that routing ends when no tools called."""
    message_without_tools = AIMessage(content="Final answer")
    
    state = AgentState(messages=[message_without_tools])
    
    result = should_continue(state)
    
    assert result == "END"
```

---

## Testing State Management

### Testing State Reducers
```python
from langgraph.graph.message import add_messages
from langchain_core.messages import HumanMessage, AIMessage

def test_add_messages_reducer():
    """Test that message reducer properly combines messages."""
    existing = [HumanMessage(content="first")]
    new = [AIMessage(content="second")]
    
    result = add_messages(existing, new)
    
    assert len(result) == 2
    assert result[0].content == "first"
    assert result[1].content == "second"

def test_state_partial_updates():
    """Test that partial state updates merge correctly."""
    from src.agents.my_agent import AgentState
    
    initial_state = AgentState(
        messages=[],
        context="initial",
        step_count=0
    )
    
    # Simulate node returning partial update
    update = {"step_count": 1}
    
    # Manual merge (LangGraph does this automatically)
    final_state = {**initial_state, **update}
    
    assert final_state["context"] == "initial"  # Preserved
    assert final_state["step_count"] == 1       # Updated
```

---

## Testing Tools

### Basic Tool Testing
```python
from src.tools.my_tools import search_tool

def test_search_tool_basic():
    """Test tool with valid input."""
    result = search_tool.invoke({"query": "Python testing"})
    
    assert result is not None
    assert isinstance(result, str)
    assert len(result) > 0

def test_search_tool_handles_empty_query():
    """Test tool error handling for invalid input."""
    with pytest.raises(ValueError, match="Query cannot be empty"):
        search_tool.invoke({"query": ""})

@patch('src.tools.my_tools.external_api_call')
def test_search_tool_with_mocked_api(mock_api):
    """Test tool with mocked external dependency."""
    mock_api.return_value = {"results": ["result1", "result2"]}
    
    result = search_tool.invoke({"query": "test"})
    
    mock_api.assert_called_once_with("test")
    assert "result1" in result
```

---

## Common Testing Patterns

### Using Fixtures
```python
# conftest.py
import pytest
from langchain_core.messages import AIMessage

@pytest.fixture
def sample_state():
    """Reusable state fixture."""
    from src.agents.my_agent import AgentState
    return AgentState(
        messages=[("user", "test")],
        context="test context",
        step_count=0
    )

@pytest.fixture
def mock_llm_response():
    """Reusable mock LLM response."""
    return AIMessage(content="Mocked response", id="test-id")

# test_my_agent.py
def test_with_fixtures(sample_state, mock_llm_response):
    """Use fixtures in tests."""
    assert sample_state["step_count"] == 0
    assert mock_llm_response.content == "Mocked response"
```

### Parameterized Tests
```python
@pytest.mark.parametrize("input_msg,expected_route", [
    ("help me search", "tools"),
    ("thanks, goodbye", "END"),
    ("what is 2+2?", "tools"),
])
def test_routing_scenarios(input_msg, expected_route):
    """Test multiple routing scenarios."""
    state = create_state_with_message(input_msg)
    result = determine_route(state)
    assert result == expected_route
```

### Testing Error Handling
```python
def test_node_handles_llm_timeout():
    """Test graceful handling of LLM timeout."""
    with patch('src.agents.my_agent.llm') as mock_llm:
        mock_llm.invoke.side_effect = TimeoutError("LLM timeout")
        
        state = AgentState(messages=[("user", "test")])
        
        result = agent_node(state)
        
        # Should return error message, not crash
        assert "error" in result
        assert "timeout" in result["error"].lower()

def test_graph_recovers_from_node_failure():
    """Test that graph handles node failures gracefully."""
    agent = create_my_agent()
    
    with patch('src.agents.my_agent.failing_node') as mock_node:
        mock_node.side_effect = Exception("Node error")
        
        # Should not crash the entire graph
        with pytest.raises(Exception, match="Node error"):
            agent.invoke({"messages": [("user", "test")]})
```

---

## Best Practices

### 1. Assertions
```python
# ✅ GOOD - Specific assertions
assert result["step_count"] == 5
assert len(result["messages"]) == 2
assert "error" not in result

# ❌ BAD - Vague assertions
assert result
assert result["messages"]
```

### 2. Test Isolation
```python
# ✅ GOOD - Each test is independent
def test_feature_a():
    state = create_fresh_state()
    result = node(state)
    assert result["value"] == expected

# ❌ BAD - Tests depend on shared state
global_state = {}

def test_feature_a():
    global_state["value"] = 1
    
def test_feature_b():
    assert global_state["value"] == 1  # Fragile!
```

### 3. Coverage Goals
```python
# Run with coverage report
pytest --cov=src --cov-report=html tests/

# Aim for:
# - 90%+ coverage for node functions
# - 80%+ coverage for graph logic
# - 100% coverage for critical paths
```

### 4. Fast Test Execution
```python
# ✅ GOOD - Mock external calls
@patch('requests.get')
def test_fast(mock_get):
    mock_get.return_value.json.return_value = {"data": "test"}
    result = fetch_data()
    assert result == {"data": "test"}

# ❌ BAD - Real API calls slow tests
def test_slow():
    result = requests.get("https://api.example.com")  # Slow!
```

---

## End-to-End Testing

### E2E Test Pattern
```python
import pytest
from src.agents.my_agent import run_agent

@pytest.mark.e2e
@pytest.mark.slow
def test_complete_user_workflow():
    """Test realistic user scenario end-to-end."""
    # Use real LLM or sandboxed environment
    query = "What is the weather in Paris?"
    
    response = run_agent(query)
    
    # Broad assertions for E2E
    assert response is not None
    assert len(response) > 10
    assert "paris" in response.lower()

# Run only E2E tests:
# pytest -m e2e tests/
```

---

## Testing Checklist

### For Each Node:
- [ ] Test with valid state inputs
- [ ] Test edge cases (empty, null, extreme values)
- [ ] Test error handling and recovery
- [ ] Mock external dependencies (LLM, APIs)
- [ ] Verify state updates are correct
- [ ] Check that node is idempotent (if applicable)

### For Each Graph:
- [ ] Test entry point behavior
- [ ] Test all routing paths (conditional edges)
- [ ] Test termination conditions (reaches END)
- [ ] Test with various initial states
- [ ] Test state persistence (if using checkpointer)
- [ ] Verify message history preservation

### For Each Tool:
- [ ] Test with valid inputs
- [ ] Test input validation
- [ ] Test error handling
- [ ] Mock external API calls
- [ ] Verify output format

### General:
- [ ] All tests pass consistently
- [ ] Tests run in < 5 seconds (unit + integration)
- [ ] Coverage >= 80% for critical code
- [ ] No flaky tests
- [ ] Tests are documented with clear docstrings
- [ ] CI/CD pipeline includes test execution

---

## Advanced Patterns

### Testing with Real LLMs (Sandboxed)
```python
@pytest.mark.skipif(
    not os.getenv("RUN_REAL_LLM_TESTS"),
    reason="Real LLM tests disabled"
)
def test_with_real_llm():
    """Test with actual LLM (expensive, slow)."""
    agent = create_my_agent(model_name="gpt-5-nano")
    
    result = agent.invoke({
        "messages": [("user", "What is 2+2?")]
    })
    
    # Loose assertions for non-deterministic responses
    assert "4" in result["messages"][-1].content
```

### Testing Streaming Responses
```python
def test_agent_streaming():
    """Test that agent supports streaming."""
    agent = create_my_agent()
    
    chunks = []
    for chunk in agent.stream({"messages": [("user", "test")]}):
        chunks.append(chunk)
    
    assert len(chunks) > 0
    # Verify final state is complete
    final_state = chunks[-1]
    assert "messages" in final_state
```

### Testing Multi-Agent Systems
```python
def test_supervisor_delegates_correctly():
    """Test supervisor routes to correct specialist."""
    supervisor = create_supervisor_agent()
    
    # Task requiring research specialist
    result = supervisor.invoke({
        "messages": [("user", "Research quantum computing")],
        "task_type": "research"
    })
    
    assert result["assigned_agent"] == "research_specialist"
```

---

## Continuous Integration

### pytest.ini Configuration
```ini
[pytest]
testpaths = tests
python_files = test_*.py
python_classes = Test*
python_functions = test_*
addopts = 
    --verbose
    --cov=src
    --cov-report=term-missing
    --cov-report=html
    -m "not slow"
markers =
    slow: marks tests as slow (deselect with '-m "not slow"')
    e2e: marks tests as end-to-end
```

### Running Tests
```bash
# All tests (fast only)
pytest

# Include slow/E2E tests
pytest -m ""

# Specific test file
pytest tests/unit/test_nodes.py

# With coverage
pytest --cov=src --cov-report=html

# Watch mode (requires pytest-watch)
ptw
```

---

## Resources

- **pytest**: Main testing framework
- **pytest-mock**: Simplified mocking
- **pytest-cov**: Coverage reporting
- **pytest-asyncio**: For async agent testing
- **hypothesis**: Property-based testing for complex scenarios

**Remember**: Good tests make refactoring safe and catch bugs early. Invest time in comprehensive test coverage for your agents!
