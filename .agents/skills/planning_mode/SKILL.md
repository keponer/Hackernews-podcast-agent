---
description: Planning mode workflow with user approval loop
---

# Planning Mode Workflow

## Overview

Planning mode ensures all development work is properly designed and approved before implementation begins.

## Workflow Steps

```mermaid
flowchart TD
    A[Start Planning] --> B[Create Plan with Atomic Commits]
    B --> C[Present Plan & Commits in Chat]
    C --> D{User Decision}
    D -->|Requests Changes| E[Update Plan]
    E --> C
    D -->|Approves| F[Implement Commit 1]
    F --> G[Present Changes & Wait for Approval]
    G --> H{User Approves Commit?}
    H -->|Yes| I[Commit Changes]
    I --> J{More Commits?}
    J -->|Yes| K[Implement Next Commit]
    K --> G
    J -->|No| L[Development Complete]
    H -->|Requests Changes| F
```

## Process

### 1. Create Plan with Atomic Commits
- Analyze the requirements
- Design the solution architecture
- **Break down work into atomic commits**:
  - Each commit should be a self-contained, logical unit of work
  - Commits should be ordered by dependencies
  - Each commit should be independently reviewable and testable
- For each commit, identify:
  - Commit message/description
  - Files to be changed
  - Dependencies on previous commits
  - Verification steps

### 2. Present Plan & Commits in Chat
- **Present the atomic commits**:
  - List each commit with its description
  - Show what files will be changed in each commit
  - Explain the commit order and dependencies
- Highlight any important decisions or trade-offs
- Wait for user feedback

### 3. User Decision
The user can:
- **Request changes** → Go to step 4
- **Approve** → Proceed to development

### 4. Update Plan (if changes requested)
- Incorporate user feedback
- Present the updated plan in chat
- Return to step 2 (Present Plan)

> [!IMPORTANT]
> This loop continues until the user explicitly approves the plan.

### 5. Implement Commits One at a Time
- Only begin implementation after user approval of the entire plan
- **Commit-by-commit workflow**:
  1. Implement the first commit according to the plan
  2. Present the changes to the user
  3. Wait for user approval of this commit
  4. Once approved, commit the changes with the planned commit message
  5. Move to the next commit and repeat
- Switch to EXECUTION mode for implementation
- **Do not proceed to the next commit until the current one is approved and committed**

## Rules

1. **Never skip user review** - All plans must be reviewed before development
2. **Present in chat** - Show the plan directly in conversation, not as a separate file
3. **Wait for explicit approval** - Development only starts when user approves the plan
4. **Iterate as needed** - There is no limit to revision cycles
5. **Atomic commits required** - All work must be broken down into atomic, logical commits
6. **One commit at a time** - Implement and get approval for each commit before proceeding to the next
7. **Commit after approval** - Once a commit is approved by the user, commit it immediately before starting the next one
8. **Present commit structure** - The plan must clearly show the commit breakdown with descriptions and file changes
