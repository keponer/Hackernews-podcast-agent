# Roadmap

Planned improvements for the HackerNews Podcast Agent, roughly in priority order.

Already implemented (removed from earlier planning docs): local PDF/arXiv
scraping fallback, SQLite state cache with resume support, automatic TTS
server lifecycle management, and the Rich console progress dashboard.

## 1. Audio engineering: bumper music and transitions

- **Current limitation**: Audio segments are concatenated with flat silence
  pauses, so episodes sound dry.
- **Proposal**: Add a royalty-free theme song and short transition stingers;
  mix them into the roundup episode in the compression/post-processing step
  with fade-outs.

## 2. Multi-speaker / co-host dialogue mapping

- **Current limitation**: The podcast scripts are structured with dialogue
  turns but synthesize to a single narrator voice.
- **Proposal**: Generate dialogue between two hosts (e.g. analyst + inquisitive
  co-host) and map each speaker to a distinct TTS voice profile, using a
  per-speaker pitch/speed reference in `tts_server/`.

## 3. Rich show notes & captions for Telegram

- **Current limitation**: Telegram posts send only the audio file with a basic
  title; listeners cannot see the covered stories or jump to HN threads.
- **Proposal**: Compile HTML-formatted captions (roundup title, linked list of
  stories with discussion URLs, one-sentence summaries) and pass them to the
  Telegram publisher with HTML parse mode.
