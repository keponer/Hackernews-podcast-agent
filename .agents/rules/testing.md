---
trigger: always_on
---

# Testing Rule

**CRITICAL: The testing skill located at `.agent/skills/testing/SKILL.md` MUST be followed for ALL test development.**

## Mandatory Requirements

You MUST:

1. **Read the skill** - Review `.agent/skills/testing/SKILL.md` before writing or modifying any tests
2. **Follow testing pyramid** - Maintain 70% unit tests, 20% integration tests, 10% E2E tests
3. **Use proper test structure** - Organize tests in `tests/unit/`, `tests/integration/`, and `tests/e2e/`
4. **Mock external dependencies** - Use `pytest-mock` or `unittest.mock` for LLM calls and external APIs
5. **Write deterministic tests** - Tests should produce consistent results on every run
6. **Use fixtures** - Create reusable fixtures in `conftest.py` for common test setup
7. **Test state transformations** - Focus on testing state changes, not implementation details
8. **Handle errors gracefully** - Include tests for error cases and edge conditions
9. **Maintain test isolation** - Each test should be independent and not rely on shared state
10. **Document test intent** - Use clear docstrings explaining what each test validates

## Applies To

This rule applies to ALL testing work including:

- ✅ Writing new tests for agents, nodes, or tools
- ✅ Modifying existing test files
- ✅ Creating test fixtures and utilities
- ✅ Setting up test configuration (pytest.ini, conftest.py)
- ✅ Testing graph routing and conditional logic
- ✅ Integration testing with mocked LLMs
- ✅ End-to-end workflow testing
- ✅ Testing error handling and recovery
- ✅ Adding test coverage for bug fixes
