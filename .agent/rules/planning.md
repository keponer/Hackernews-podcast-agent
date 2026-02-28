---
trigger: always_on
---

# Planning Mode Rule

**CRITICAL: The planning_mode skill located at `.agent/skills/planning_mode/SKILL.md` MUST be applied to ALL development tasks without exception.**

## Mandatory Requirements

You MUST:

1. **Read the skill** - Review `.agent/skills/planning_mode/SKILL.md` before starting any code changes
2. **Create atomic commit plan** - Break down all work into logical, self-contained commits
3. **Present plan in chat** - Show the complete plan with commit structure to the user
4. **Wait for plan approval** - Do not proceed with implementation until the user explicitly approves the plan
5. **Implement one commit at a time** - Work on commits sequentially, never in parallel
6. **Get approval for each commit** - Present changes and wait for user approval before committing
7. **Commit immediately after approval** - Once approved, commit the changes before starting the next commit
8. **Never skip steps** - Follow the complete workflow for every development task

## Applies To

This rule applies to ALL code changes including:

- ✅ New features
- ✅ Bug fixes
- ✅ Refactoring tasks
- ✅ Code modifications
- ✅ Architecture changes
- ✅ Configuration updates
- ✅ Any file changes in the codebase
