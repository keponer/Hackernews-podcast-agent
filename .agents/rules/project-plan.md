---
trigger: always_on
---

# Project Plan Rule

**CRITICAL: The project plan located at `PROJECT_PLAN.md` MUST be read and followed for ALL development work on this project.**

## Project Overview

This project is the **HackerNews Podcast Agent** — an automated weekly podcast generator that:

1. Fetches the **Top 10 stories** from Hacker News via its public API
2. Reads and processes each story's source content and community comments
3. Summarizes the information using a **local LLM** (Qwen3.5 via llama.cpp)
4. Generates **podcast scripts** — both a weekly roundup and per-story deep-dives
5. Converts scripts to audio using a **TTS LLM**
6. Produces **11 audio files per week** (1 roundup + 10 individual episodes)

## Project Structure

| Layer | Path | Purpose |
|-------|------|---------|
| Tools | `src/tools/` | HN API, scraper, summarizer, scriptwriter, TTS |
| Agents | `src/agents/` | content, podcast, audio, and pipeline agents |
| Config | `src/config/` | Settings for LLM endpoints, output dir, story count |
| Prompts | `src/prompts/` | Prompt templates for summarization and scripting |
| Entry point | `src/main.py` | CLI runner |

## Key Technical Decisions

| # | Topic | Decision |
|---|-------|----------|
| 1 | Local LLM | **Qwen3.5** via **llama.cpp** |
| 2 | TTS | Local model — to be spiked |
| 3 | Podcast format | Single narrator initially; 2-host later |
| 4 | Audio format | To be spiked |
| 5 | Scheduling | To be spiked |
| 6 | Story filtering | By score/ranking; skip job postings |

## Mandatory Requirements

You MUST:

1. **Read `PROJECT_PLAN.md`** — Review it before starting any task to understand the current phase, to-do items, decisions, and architecture
2. **Respect the phase order** — Work through phases sequentially: Data Collection → Content Processing → Audio Generation → Agents & Orchestration → Runner & Delivery
3. **Follow the directory structure** — Place code under the correct path (`src/tools/`, `src/agents/`, `src/config/`, `src/prompts/`)
4. **Honour technical decisions** — Use the decided LLM (Qwen3.5 / llama.cpp) and follow existing decisions in the Decisions table
5. **Update the To-Do list** — Mark items as complete in `PROJECT_PLAN.md` when they are done
6. **Use the Discovered Issues section** — Log unexpected issues or new requirements under the *Discovered Issues & Extras* section
7. **Check before adding new decisions** — Verify the Decisions table before choosing any technology or approach
8. **Keep the plan current** — Update `PROJECT_PLAN.md` whenever the project's needs change: new phases, revised decisions, changed architecture, or updated scope. The plan is a living document and must always reflect reality

## Applies To

This rule applies to ALL work on this project including:

- ✅ Implementing new tools or agents
- ✅ Writing or modifying prompts
- ✅ Adding configuration settings
- ✅ Architectural decisions
- ✅ Writing tests (unit, integration, E2E)
- ✅ CLI or scheduling work
- ✅ Any file changes in the codebase
