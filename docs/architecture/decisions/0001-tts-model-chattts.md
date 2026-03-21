# Architecture Decision Record: 0001 - TTS Model Selection

## Status
Accepted

## Context
The HackerNews Podcast Agent is designed to fetch the top 10 stories from Hacker News, summarize their content, and generate podcast scripts consisting of a weekly roundup and individual deep-dives. 

To convert these language model scripts into audio (Text-to-Speech), we require a local TTS model capable of producing high-quality, listenable speech that can run securely and affordably without external API dependencies. 

For the initial phases, the podcast features a single narrator. Ultimately, the project roadmap includes a "dual-host" conversational format.

We evaluated three leading local open-weights TTS models:
1. **Kokoro TTS (82M)**: A highly optimized, blazing fast model running on <2GB VRAM. It produces very clean, stable speech across multiple languages but lacks native conversational control tokens.
2. **XTTSv2**: A mature model renowned for zero-shot voice cloning capabilities in just 6 seconds, though it requires more VRAM (4-10GB) and generates audio slower than Kokoro.
3. **ChatTTS**: A robust model explicitly designed for conversational context, trained on over 100,000 hours of dialogue. It requires substantial compute (~8GB VRAM) but supports conversational prosody tags like `[laugh]` and `[break]`, ideal for multi-speaker podcasts.

## Decision
We chose to adopt **ChatTTS** as our local TTS engine.

## Rationale
While Kokoro and XTTSv2 are exceptionally capable models, ChatTTS provides a structural advantage for our end-goal: a conversational podcast. The ability to natively inject organic pauses, laughter, and interpersonal conversational markers (`[laugh]`, `[break]`) directly from our LLM scriptwriter's prompt output means we can create a much more convincing and engaging final product. 

Even though we are currently operating in a single-narrator paradigm, adopting ChatTTS immediately allows the orchestration and pipeline code to grow with the model's features, positioning the project perfectly for the planned dual-host expansion.

## Consequences
- The local environment will require a GPU with at least 8GB of VRAM to comfortably synthesize audio in batch lengths without memory issues.
- Our LLM prompting for the `scriptwriter` tool will eventually need to be augmented to properly emit ChatTTS-specific prosody tokens to take full advantage of the engine.
