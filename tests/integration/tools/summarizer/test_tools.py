"""Integration tests for the Summarizer tools.

Two test groups:

1. **Mock path** (always runs) — patches MOCK_SUMMARIZER_TOOLS=true and verifies
   that both tools return correctly typed, populated objects via the mock client.
   Requires no external services.

2. **Real LLM path** (skipped unless RUN_LLM_INTEGRATION_TESTS=true) — patches
   MOCK_SUMMARIZER_TOOLS=false and calls the real SummarizerRealClient, which
   connects to the local LLM server (llama.cpp / LM Studio) via the OpenAI-
   compatible endpoint. Set RUN_LLM_INTEGRATION_TESTS=true in your environment
   to run these tests.
"""

import os
from collections.abc import Generator
from unittest.mock import patch

import pytest

from src.tools.summarizer.models import ArticleSummary, CommentsSummary
from src.tools.summarizer.tools import summarize_article, summarize_comments

# ---------------------------------------------------------------------------
# Shared fixtures
# ---------------------------------------------------------------------------

SAMPLE_ARTICLE_TITLE = "Why Python Continues to Dominate Data Science"
SAMPLE_ARTICLE_TEXT = (
    "Python has become the de-facto language for data science over the past decade. "
    "Its readable syntax, extensive ecosystem of libraries (NumPy, pandas, "
    "scikit-learn, PyTorch), and a large, active community have made it the first "
    "choice for researchers and practitioners alike. Recent surveys confirm that over "
    "70% of data scientists use Python as their primary language. Performance concerns "
    "remain, but Cython, Numba, and GPU acceleration have largely neutralised that "
    "objection."
)

SAMPLE_STORY_ID = 99999
SAMPLE_COMMENTS_TEXT = (
    "I've been using Python for ML for six years and I can't imagine switching. "
    "The ecosystem lock-in is real but so is the productivity gain. "
    "---"
    "Julia is significantly faster for numerical work. "
    "Python won because of marketing, not merit. "
    "---"
    "The notebook paradigm (Jupyter) played a huge role in adoption. "
    "It lowered the barrier for scientists who aren't software engineers. "
    "---"
    "pandas 2.0 with the Arrow backend finally addresses my biggest performance "
    "complaint."
)


# ---------------------------------------------------------------------------
# Group 1: Mock path (always runs, no LLM required)
# ---------------------------------------------------------------------------


@pytest.fixture()
def enable_mock_mode() -> Generator[None, None, None]:
    """Patch MOCK_SUMMARIZER_TOOLS=true so tests use the mock client."""
    with patch.dict(os.environ, {"MOCK_SUMMARIZER_TOOLS": "true"}):
        from src.config.summarizer_settings import summarizer_settings

        with patch.object(summarizer_settings, "MOCK_SUMMARIZER_TOOLS", True):
            yield


@pytest.mark.integration
def test_summarize_article_mock_mode(enable_mock_mode: None) -> None:  # noqa: ARG001
    """summarize_article returns a populated ArticleSummary via the mock client."""
    result = summarize_article.invoke(
        {"title": SAMPLE_ARTICLE_TITLE, "text": SAMPLE_ARTICLE_TEXT}
    )

    assert isinstance(result, ArticleSummary)
    assert result.title == SAMPLE_ARTICLE_TITLE
    assert isinstance(result.hook, str) and len(result.hook) > 0
    assert isinstance(result.key_points, list) and len(result.key_points) > 0
    assert all(isinstance(kp, str) and len(kp) > 0 for kp in result.key_points)
    assert isinstance(result.summary, str) and len(result.summary) > 0


@pytest.mark.integration
def test_summarize_comments_mock_mode(enable_mock_mode: None) -> None:  # noqa: ARG001
    """summarize_comments returns a populated CommentsSummary via the mock client."""
    result = summarize_comments.invoke(
        {"story_id": SAMPLE_STORY_ID, "comments_text": SAMPLE_COMMENTS_TEXT}
    )

    assert isinstance(result, CommentsSummary)
    assert result.story_id == SAMPLE_STORY_ID
    assert isinstance(result.total_comments_analyzed, int)
    assert result.total_comments_analyzed > 0
    assert isinstance(result.key_insights, list) and len(result.key_insights) > 0
    assert all(isinstance(i, str) and len(i) > 0 for i in result.key_insights)
    assert (
        isinstance(result.notable_perspectives, list)
        and len(result.notable_perspectives) > 0
    )
    assert isinstance(result.summary, str) and len(result.summary) > 0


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
    """Patch MOCK_SUMMARIZER_TOOLS=false so tests use the real LLM client."""
    with patch.dict(os.environ, {"MOCK_SUMMARIZER_TOOLS": "false"}):
        from src.config.summarizer_settings import summarizer_settings

        with patch.object(summarizer_settings, "MOCK_SUMMARIZER_TOOLS", False):
            yield


@pytest.mark.integration
@pytest.mark.skipif(not _RUN_LLM_TESTS, reason=_SKIP_REASON)
def test_summarize_article_real_llm(disable_mock_mode: None) -> None:  # noqa: ARG001
    """summarize_article calls the real local LLM and returns a valid ArticleSummary.

    Requires a running local LLM server at LOCAL_LLM_API_BASE (default:
    http://localhost:1234/v1). Enable with RUN_LLM_INTEGRATION_TESTS=true.
    """
    result = summarize_article.invoke(
        {"title": SAMPLE_ARTICLE_TITLE, "text": SAMPLE_ARTICLE_TEXT}
    )

    print("\n--- ArticleSummary (real LLM) ---")
    print(f"title      : {result.title}")
    print(f"hook       : {result.hook}")
    print(f"key_points : {result.key_points}")
    print(f"summary    : {result.summary}")
    print("---")

    assert isinstance(result, ArticleSummary)
    assert isinstance(result.hook, str) and len(result.hook) > 0
    assert isinstance(result.key_points, list) and len(result.key_points) >= 1
    assert isinstance(result.summary, str) and len(result.summary) > 0


@pytest.mark.integration
@pytest.mark.skipif(not _RUN_LLM_TESTS, reason=_SKIP_REASON)
def test_summarize_comments_real_llm(disable_mock_mode: None) -> None:  # noqa: ARG001
    """summarize_comments calls the real local LLM and returns a valid CommentsSummary.

    Requires a running local LLM server at LOCAL_LLM_API_BASE (default:
    http://localhost:1234/v1). Enable with RUN_LLM_INTEGRATION_TESTS=true.
    """
    result = summarize_comments.invoke(
        {"story_id": SAMPLE_STORY_ID, "comments_text": SAMPLE_COMMENTS_TEXT}
    )

    print("\n--- CommentsSummary (real LLM) ---")
    print(f"story_id              : {result.story_id}")
    print(f"total_comments_analyzed: {result.total_comments_analyzed}")
    print(f"key_insights          : {result.key_insights}")
    print(f"notable_perspectives  : {result.notable_perspectives}")
    print(f"summary               : {result.summary}")
    print("---")

    assert isinstance(result, CommentsSummary)
    assert result.story_id == SAMPLE_STORY_ID
    assert isinstance(result.key_insights, list) and len(result.key_insights) >= 1
    assert isinstance(result.notable_perspectives, list)
    assert len(result.notable_perspectives) >= 1
    assert isinstance(result.summary, str) and len(result.summary) > 0
