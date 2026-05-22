# HackerNews Podcast Agent — Project Improvement Tasks

Based on a detailed review of the project architecture, services, and pipeline implementation, this document outlines prioritized tasks to improve the robustness, audio quality, developer experience, and features of the HackerNews Podcast Agent.

---

## 📋 Summary of Improvements

```mermaid
mindmap
  root((HN Podcast Agent))
    Scraping & Content
      PDF & arXiv Parsing
      Smart Domain Fallbacks
    Audio Engineering
      Bumper Intro/Outro Music
      Transition Jingles
      Auto Voice Pitch Normalization
    TTS Orchestration
      Multi-Host Alice & Bob
      Server Lifecycle Manager
    Reliability
      State-based Caching
      Resume failing runs
    Delivery & UX
      Rich HTML Show Notes
      TUI & Interactive CLI
```

---

## 🛠️ Detailed Tasks & Action Plans

### 1. Robust Scraper: PDF & arXiv Parsing
* **Current Limitation**: `ScraperReaderClient` explicitly skips any URL ending with `.pdf`. Many top Hacker News stories link directly to academic papers on arXiv or other PDFs, causing the pipeline to miss source content.
* **Impact**: 🔴 High
* **Proposed Implementation**:
  1. Add a fallback mechanism in `ScraperReaderClient.scrape`:
     - If the URL ends with `.pdf` or contains `arxiv.org/pdf/`, download the PDF file using `requests`.
     - Extract text locally using `pypdf` or `pymupdf` (fitz).
  2. For arXiv URLs, automatically rewrite `arxiv.org/pdf/<id>.pdf` to `arxiv.org/abs/<id>` to scrape the HTML abstract page if PDF parsing fails.
  3. Clean extracted text to remove headers, footers, and reference sections to save LLM context tokens.

---

### 2. Audio Engineering: Bumper Music & Transitions
* **Current Limitation**: Audio segments are concatenated with flat silence pauses. The generated podcast sounds clinical and raw without intro music or segment transitions.
* **Impact**: 🟡 Medium
* **Proposed Implementation**:
  1. Add a royalty-free theme song `.wav` file to `src/services/audio_converter/assets/`.
  2. Modify `src/pipeline/compression_step.py` or create an `audio_postprocessor` service using `pydub`:
     - Mix intro theme music at the beginning of the roundup episode with a smooth volume fade-out.
     - Add short sound transition effects/chimes between individual story roundups.
     - Add an outro bumper with a fading theme.

---

### 3. Multi-Speaker / Co-Host Dialogue Mapping
* **Current Limitation**: The podcast scripts are structured with dialogue turns, but currently target a single narrator voice or default voice configuration.
* **Impact**: 🟡 Medium
* **Proposed Implementation**:
  1. Refactor scriptwriter prompts under `src/prompts/scriptwriter.py` to generate dialogue explicitly between two hosts (e.g., **Alice** - technical analyst, and **Bob** - inquisitive host).
  2. Update the local TTS server (`tts_server/api.py` and `tts_server/engine.py`) to parse speaker fields:
     - Map **Alice** to a specific high-quality custom voice profile (e.g., `en-Frank_man` or a custom female voice).
     - Map **Bob** to a distinct speaker profile with a separate gold pitch reference standard.
     - Adjust individual voice parameters (speed, pitch gating) depending on the speaker turn.

---

### 4. Caching & Pipeline Resume Support
* **Current Limitation**: If the pipeline fails during the audio synthesis or Telegram upload stage, you must run the entire pipeline again. This causes repeated LLM calls, re-scraping web pages, and high GPU usage.
* **Impact**: 🟢 Low-Medium
* **Proposed Implementation**:
  1. Introduce a JSON/SQLite-based local cache in `src/utils/cache.py`.
  2. Cache fetched stories, scraped articles (keyed by URL), and generated summaries/scripts (keyed by source content hashes).
  3. Add a `--resume` flag to the CLI (`src/main.py`) which checks if a previous run is partially complete and skips already-completed pipeline phases.

---

### 5. Automated TTS Server Lifecycle Management
* **Current Limitation**: The pipeline expects the standalone local TTS server to be running on port 8000. If it's offline, the run crashes.
* **Impact**: 🟡 Medium
* **Proposed Implementation**:
  1. Add a check in `src/pipeline/audio_step.py` to ping `http://localhost:8000/health`.
  2. If the health check fails, spawn the standalone TTS server automatically as a background subprocess using `sys.executable -m tts_server.main serve`.
  3. Wait for the server to report healthy before starting audio synthesis.
  4. Automatically shut down the spawned server process once the pipeline terminates.

---

### 6. Rich Show Notes & Captions for Telegram
* **Current Limitation**: Telegram posts only send the audio file with a basic performer title. Listeners can't see what stories are covered or click on original HN threads.
* **Impact**: 🟡 Medium
* **Proposed Implementation**:
  1. Enhance `src/pipeline/delivery_step.py` to compile beautiful, HTML-formatted captions/show notes:
     - Title of the roundup.
     - Interactive list of the top 10 stories with clickable links to the original article and the Hacker News discussion thread.
     - Brief 1-sentence summaries of each story.
  2. Pass this caption to `TelegramPublisher.publish_audio` using `ParseMode.HTML`.

---

### 7. Rich Console Progress Dashboard
* **Current Limitation**: Running the CLI produces long scrolling logging output. It can be hard to track real-time progress.
* **Impact**: 🟢 Low
* **Proposed Implementation**:
  1. Integrate the `rich` library to create a beautiful progress dashboard.
  2. Replace basic logs with a live-updating table showing each story's pipeline status:
     - Scrape Status (✅ Scraped / ❌ Failed)
     - Summary Generation (⏳ Pending / ✅ Done)
     - Audio Synthesis (0% -> 100% progress bar)
     - Size & duration estimations.
