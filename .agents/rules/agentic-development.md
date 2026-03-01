---
trigger: always_on
---

# Agentic Development Rule

**CRITICAL: The agentic_development skill located at `.agent/skills/agentic_development/SKILL.md` MUST be followed for ALL LangGraph agent development.**

## Mandatory Requirements

You MUST:

1. **Read the skill** - Review `.agent/skills/agentic_development/SKILL.md` before implementing any agent-related code
2. **Follow architectural patterns** - Adhere to state-first design, single responsibility nodes, and explicit routing
3. **Use proper project structure** - Organize code according to the defined structure (agents/, tools/, prompts/, config/)
4. **Implement correct state management** - Use TypedDict with proper annotations and reducers
5. **Write clean nodes** - Nodes should accept state and return partial updates, be pure when possible
6. **Apply best practices** - Include error handling, testing, observability, and performance optimization
7. **Follow naming conventions** - Use standardized naming for agents, nodes, states, and tools
8. **Document thoroughly** - Add docstrings, type hints, and comments as specified

## Applies To

This rule applies to ALL LangGraph development including:

- ✅ Creating new agents
- ✅ Modifying existing agents
- ✅ Adding nodes to graphs
- ✅ Implementing state management
- ✅ Tool integrations
- ✅ Graph routing logic
- ✅ Agent testing and debugging
- ✅ Multi-agent systems