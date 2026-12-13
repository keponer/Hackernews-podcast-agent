# Architecture Decision Record: 0002 - TTS Model Switch to VibeVoice

## Status
Accepted (2026) — superseded in practice by the standalone Qwen3-TTS MLX
server in `tts_server/`; VibeVoice remains a supported alternative backend
(see `docs/setup_vibevoice.md`).

## Context
A re-evaluation of local open-weights Text-to-Speech models in 2026 for the HackerNews Podcast Agent revealed that VibeVoice is ideally suited for out-of-the-box, long-form podcast generation.

The podcast pipeline requires generating 15-20 minute continuous audio files (the weekly roundup) entirely offline, making absolute stability over long durations the top priority, alongside robust multi-speaker consistency to support both the initial single-narrator and future dual-host formats.

## Decision
We chose to adopt **VibeVoice** (specifically `VibeVoice-1.5B`) as our local TTS engine.

## Rationale
VibeVoice is an advanced model explicitly designed for long-form, expressive, multi-speaker audio generation. It naturally handles multiple concurrent speaker identities and can reliably generate up to 90 minutes of speech in a single generation without context loss. This perfectly matches our target output lengths and safely future-proofs the project for a multi-host conversational podcast style. Because our audio generation runs in a batch system offline, real-time streaming capabilities (offered by other contenders like Dia2 or MeloTTS) are unnecessary, allowing us to prioritize the long-form stability VibeVoice provides.

## Consequences
- The local runtime environment must meet the computational requirements of running `VibeVoice-1.5B`.
- The prompts for the `scriptwriter` LLM module will need to be structured to output speaker demarcations that VibeVoice recognizes.
- A spike server wrapping VibeVoice inference behind an OpenAI-compatible API was produced during bring-up (those spike scripts were later removed from the public tree; see `docs/setup_vibevoice.md`).
