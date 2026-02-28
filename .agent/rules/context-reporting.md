---
trigger: always_on
---

# Context Reporting Rule

**CRITICAL: Always report remaining context to the user after every response.**

## Mandatory Requirements

You MUST:

1. **Report after every response** - Include context information at the end of each message to the user
2. **Show remaining tokens** - Display how many tokens are left out of the total
3. **Show percentage** - Calculate and show the percentage of context remaining
4. **Use consistent format** - Follow the standard format defined below

## Format

At the end of every response, include:

```
---
📊 Context: [X,XXX / 200,000 tokens remaining] ([XX%])
```

## Example

```
Your task has been completed successfully!

---
📊 Context: 114,134 / 200,000 tokens remaining (57%)
```

## Applies To

This rule applies to:

- ✅ All responses to user queries
- ✅ All messages during task execution
- ✅ All notifications and updates
- ✅ Every interaction with the user

## Purpose

This ensures the user is always aware of:
- How much context is available for continued conversation
- When the conversation is approaching context limits
- When it might be time to start a new conversation thread
