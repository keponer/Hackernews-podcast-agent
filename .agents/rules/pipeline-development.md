# Pipeline Development Rule

**CRITICAL: The pipeline_development skill located at `.agents/skills/pipeline_development/SKILL.md` MUST be followed for ALL pipeline orchestration development.**

## Mandatory Requirements

You MUST:

1. **Read the skill** - Review `.agents/skills/pipeline_development/SKILL.md` before implementing any pipeline-related code
2. **Follow deterministic patterns** - Adhere to strict, predictable loops and sequences without LLM-driven routing 
3. **Use proper project structure** - Organize code according to the defined structure (pipeline/, tools/, prompts/, config/)
4. **Implement explicit state passing** - Pass well-defined Pydantic models between steps
5. **Write focused steps** - Pipeline steps should accept state and return results, maintaining single responsibility
6. **Apply best practices** - Include strict error handling, testing, observability, and performance optimization
7. **Follow naming conventions** - Use standardized naming for modules, steps, and tools
8. **Document thoroughly** - Add docstrings, type hints, and comments as specified

## Applies To

This rule applies to ALL pipeline development including:

- ✅ Creating new pipeline steps
- ✅ Modifying existing steps
- ✅ Integrating tools into the orchestrator
- ✅ Error handling and retry logic
- ✅ Data transformations between phases
- ✅ Pipeline testing and debugging
