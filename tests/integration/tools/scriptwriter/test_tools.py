"""Integration tests for the Script Writer tools.

Two test groups:

1. **Mock path** (always runs) — patches MOCK_SCRIPTWRITER_TOOLS=true and verifies
   that both tools return correctly typed, populated objects via the mock client.
   Requires no external services.

2. **Real LLM path** (skipped unless RUN_LLM_INTEGRATION_TESTS=true) — patches
   MOCK_SCRIPTWRITER_TOOLS=false and calls the real ScriptWriterRealClient, which
   connects to the local LLM server. Set RUN_LLM_INTEGRATION_TESTS=true in your
   environment to run these tests.
"""

import os
from collections.abc import Generator
from unittest.mock import patch

import pytest

from src.tools.scriptwriter.models import DialogueTurn, PodcastScript, RoundupScript
from src.tools.scriptwriter.tools import generate_roundup_script, generate_story_script
from src.tools.summarizer.models import ArticleSummary, CommentsSummary

# ---------------------------------------------------------------------------
# Shared fixtures
# ---------------------------------------------------------------------------

SAMPLE_STORY_ID = 11111

SAMPLE_ARTICLE_SUMMARY = ArticleSummary(
    title="Understanding Python 3.13 Features",
    hook="Python 3.13 drops the GIL!",
    key_points=["Free-threaded build", "JIT compiler improvements"],
    summary="Python 3.13 introduces experimental free-threading and a new JIT.",
)

SAMPLE_COMMENTS_SUMMARY = CommentsSummary(
    story_id=SAMPLE_STORY_ID,
    total_comments_analyzed=150,
    key_insights=["Users are excited but cautious about C-extension compatibility"],
    notable_perspectives=[],
    summary=(
        "The community is looking forward to the performance gains "
        "but expects a long transition period."
    ),
)

SAMPLE_STORY_SCRIPTS = [
    PodcastScript(
        story_id=1,
        title="Python 3.13",
        dialogue=[
            DialogueTurn(
                speaker="Host", text="Let's talk about the new Python release."
            )
        ],
    ),
    PodcastScript(
        story_id=2,
        title="Rust in the Linux Kernel",
        dialogue=[
            DialogueTurn(speaker="Host", text="Another big topic is Rust in Linux.")
        ],
    ),
]


# ---------------------------------------------------------------------------
# Group 1: Mock path (always runs, no LLM required)
# ---------------------------------------------------------------------------


@pytest.fixture()
def enable_mock_mode() -> Generator[None, None, None]:
    """Patch MOCK_SCRIPTWRITER_TOOLS=true so tests use the mock client."""
    with patch.dict(os.environ, {"MOCK_SCRIPTWRITER_TOOLS": "true"}):
        from src.config.scriptwriter_settings import scriptwriter_settings

        with patch.object(scriptwriter_settings, "MOCK_SCRIPTWRITER_TOOLS", True):
            yield


@pytest.mark.integration
@pytest.mark.usefixtures("enable_mock_mode")
def test_generate_story_script_mock_mode() -> None:
    """generate_story_script returns a PodcastScript via the mock client."""
    result = generate_story_script.invoke(
        {
            "story_id": SAMPLE_STORY_ID,
            "article_summary": SAMPLE_ARTICLE_SUMMARY,
            "comments_summary": SAMPLE_COMMENTS_SUMMARY,
        }
    )

    assert isinstance(result, PodcastScript)
    assert result.story_id == SAMPLE_STORY_ID
    assert result.title == "Understanding Python 3.13 Features"
    assert len(result.dialogue) > 0
    assert all(isinstance(turn, DialogueTurn) for turn in result.dialogue)


@pytest.mark.integration
@pytest.mark.usefixtures("enable_mock_mode")
def test_generate_roundup_script_mock_mode() -> None:
    """generate_roundup_script returns a RoundupScript via the mock client."""
    result = generate_roundup_script.invoke({"story_scripts": SAMPLE_STORY_SCRIPTS})

    assert isinstance(result, RoundupScript)
    assert len(result.dialogue) > 0
    assert all(isinstance(turn, DialogueTurn) for turn in result.dialogue)


# ---------------------------------------------------------------------------
# Group 2: Real LLM path (skipped unless RUN_LLM_INTEGRATION_TESTS=true)
# ---------------------------------------------------------------------------

_RUN_LLM_TESTS = os.getenv("RUN_LLM_INTEGRATION_TESTS", "false").lower() == "true"
_SKIP_REASON = (
    "Real LLM integration tests are disabled. "
    "Set RUN_LLM_INTEGRATION_TESTS=true to enable them."
)


@pytest.fixture()
def disable_mock_mode() -> Generator[None, None, None]:
    """Patch MOCK_SCRIPTWRITER_TOOLS=false so tests use the real LLM client."""
    with patch.dict(os.environ, {"MOCK_SCRIPTWRITER_TOOLS": "false"}):
        from src.config.scriptwriter_settings import scriptwriter_settings

        with patch.object(scriptwriter_settings, "MOCK_SCRIPTWRITER_TOOLS", False):
            yield


@pytest.mark.integration
@pytest.mark.skipif(not _RUN_LLM_TESTS, reason=_SKIP_REASON)
@pytest.mark.usefixtures("disable_mock_mode")
def test_generate_story_script_real_llm() -> None:
    """generate_story_script calls real LLM and returns a valid PodcastScript."""
    result = generate_story_script.invoke(
        {
            "story_id": SAMPLE_STORY_ID,
            "article_summary": SAMPLE_ARTICLE_SUMMARY,
            "comments_summary": SAMPLE_COMMENTS_SUMMARY,
        }
    )

    print("\n--- PodcastScript (real LLM) ---")
    print(f"story_id : {result.story_id}")
    print(f"title    : {result.title}")
    for turn in result.dialogue:
        print(f"[{turn.speaker}]: {turn.text}")
    print("---")

    assert isinstance(result, PodcastScript)
    assert len(result.dialogue) >= 1
    assert all(isinstance(t, DialogueTurn) for t in result.dialogue)
    assert any("Python" in t.text for t in result.dialogue)


@pytest.mark.integration
@pytest.mark.skipif(not _RUN_LLM_TESTS, reason=_SKIP_REASON)
@pytest.mark.usefixtures("disable_mock_mode")
def test_generate_roundup_script_real_llm() -> None:
    """generate_roundup_script calls real LLM and returns a valid RoundupScript."""
    result = generate_roundup_script.invoke({"story_scripts": SAMPLE_STORY_SCRIPTS})

    print("\n--- RoundupScript (real LLM) ---")
    for turn in result.dialogue:
        print(f"[{turn.speaker}]: {turn.text}")
    print("---")

    assert isinstance(result, RoundupScript)
    assert len(result.dialogue) >= 1
    assert all(isinstance(t, DialogueTurn) for t in result.dialogue)
