"""Unit tests for the real scriptwriter client retry logic."""

from unittest.mock import MagicMock, patch

import pytest

from src.config.scriptwriter_settings import scriptwriter_settings
from src.services.scriptwriter.clients.real_client import ScriptWriterRealClient
from src.services.scriptwriter.models import DialogueTurn, PodcastScript, RoundupScript
from src.services.summarizer.models import ArticleSummary, CommentsSummary


@pytest.fixture
def article_summary() -> ArticleSummary:
    """Fixture for ArticleSummary."""
    return ArticleSummary(
        title="Test Story",
        hook="Test hook",
        key_points=[],
        summary="Test summary",
    )


@pytest.fixture
def comments_summary() -> CommentsSummary:
    """Fixture for CommentsSummary."""
    return CommentsSummary(
        story_id=1,
        total_comments_analyzed=0,
        key_insights=[],
        notable_perspectives=[],
        summary="Test summary",
    )


def test_generate_story_script_success_first_try(
    article_summary: ArticleSummary, comments_summary: CommentsSummary
) -> None:
    """Test generating a story script succeeds on the first try if long enough."""
    client = ScriptWriterRealClient()

    with patch(
        "src.services.scriptwriter.clients.real_client.get_local_llm"
    ) as mock_get_llm:
        mock_llm = MagicMock()
        mock_structured_llm = MagicMock()
        mock_get_llm.return_value = mock_llm
        mock_llm.with_structured_output.return_value = mock_structured_llm

        # Create a mock script with exactly the minimum words
        min_words = scriptwriter_settings.STORY_SCRIPT_MIN_WORDS
        mock_script = PodcastScript(
            story_id=1,
            title="Test",
            dialogue=[DialogueTurn(speaker="Host", text="word " * min_words)],
        )
        mock_structured_llm.invoke.return_value = mock_script

        result = client.generate_story_script(1, article_summary, comments_summary)

        assert result == mock_script
        assert mock_structured_llm.invoke.call_count == 1


def test_generate_story_script_success_second_try(
    article_summary: ArticleSummary, comments_summary: CommentsSummary
) -> None:
    """Test generating a story script retries if the first one is too short."""
    client = ScriptWriterRealClient()

    with patch(
        "src.services.scriptwriter.clients.real_client.get_local_llm"
    ) as mock_get_llm:
        mock_llm = MagicMock()
        mock_structured_llm = MagicMock()
        mock_get_llm.return_value = mock_llm
        mock_llm.with_structured_output.return_value = mock_structured_llm

        min_words = scriptwriter_settings.STORY_SCRIPT_MIN_WORDS
        short_script = PodcastScript(
            story_id=1,
            title="Test",
            dialogue=[DialogueTurn(speaker="Host", text="too short")],
        )
        good_script = PodcastScript(
            story_id=1,
            title="Test",
            dialogue=[DialogueTurn(speaker="Host", text="word " * min_words)],
        )
        mock_structured_llm.invoke.side_effect = [short_script, good_script]

        result = client.generate_story_script(1, article_summary, comments_summary)

        assert result == good_script
        assert mock_structured_llm.invoke.call_count == 2


def test_generate_story_script_failure_after_3_tries(
    article_summary: ArticleSummary, comments_summary: CommentsSummary
) -> None:
    """Test generating a story script fails with ValueError after 3 short scripts."""
    client = ScriptWriterRealClient()

    with patch(
        "src.services.scriptwriter.clients.real_client.get_local_llm"
    ) as mock_get_llm:
        mock_llm = MagicMock()
        mock_structured_llm = MagicMock()
        mock_get_llm.return_value = mock_llm
        mock_llm.with_structured_output.return_value = mock_structured_llm

        short_script = PodcastScript(
            story_id=1,
            title="Test",
            dialogue=[DialogueTurn(speaker="Host", text="too short")],
        )
        mock_structured_llm.invoke.return_value = short_script

        with pytest.raises(
            ValueError,
            match="Failed to generate valid script for story 1 after 3 attempts",
        ):
            client.generate_story_script(1, article_summary, comments_summary)

        assert mock_structured_llm.invoke.call_count == 3


def test_generate_roundup_script_success_first_try() -> None:
    """Test generating a roundup script succeeds on the first try if long enough."""
    client = ScriptWriterRealClient()

    with patch(
        "src.services.scriptwriter.clients.real_client.get_local_llm"
    ) as mock_get_llm:
        mock_llm = MagicMock()
        mock_structured_llm = MagicMock()
        mock_get_llm.return_value = mock_llm
        mock_llm.with_structured_output.return_value = mock_structured_llm

        min_words = scriptwriter_settings.ROUNDUP_SCRIPT_MIN_WORDS
        mock_script = RoundupScript(
            dialogue=[DialogueTurn(speaker="Host", text="word " * min_words)]
        )
        mock_structured_llm.invoke.return_value = mock_script

        result = client.generate_roundup_script([])

        assert result == mock_script
        assert mock_structured_llm.invoke.call_count == 1


def test_generate_roundup_script_failure_after_3_tries() -> None:
    """Test generating a roundup script fails with ValueError after 3 short scripts."""
    client = ScriptWriterRealClient()

    with patch(
        "src.services.scriptwriter.clients.real_client.get_local_llm"
    ) as mock_get_llm:
        mock_llm = MagicMock()
        mock_structured_llm = MagicMock()
        mock_get_llm.return_value = mock_llm
        mock_llm.with_structured_output.return_value = mock_structured_llm

        short_script = RoundupScript(
            dialogue=[DialogueTurn(speaker="Host", text="too short")]
        )
        mock_structured_llm.invoke.return_value = short_script

        with pytest.raises(
            ValueError, match="Failed to generate valid roundup script after 3 attempts"
        ):
            client.generate_roundup_script([])

        assert mock_structured_llm.invoke.call_count == 3


def test_generate_roundup_script_fails_if_too_many_turns() -> None:
    """Test generating a roundup script fails if it has too many turns."""
    client = ScriptWriterRealClient()

    with patch(
        "src.services.scriptwriter.clients.real_client.get_local_llm"
    ) as mock_get_llm:
        mock_llm = MagicMock()
        mock_structured_llm = MagicMock()
        mock_get_llm.return_value = mock_llm
        mock_llm.with_structured_output.return_value = mock_structured_llm

        min_words = scriptwriter_settings.ROUNDUP_SCRIPT_MIN_WORDS
        max_turns_allowed = scriptwriter_settings.ROUNDUP_SCRIPT_MAX_TURNS + 5

        # Enough words, but too many turns
        long_turns_script = RoundupScript(
            dialogue=[DialogueTurn(speaker="Host", text="word " * min_words)]
            * (max_turns_allowed + 1)
        )
        mock_structured_llm.invoke.return_value = long_turns_script

        with pytest.raises(
            ValueError, match="Failed to generate valid roundup script after 3 attempts"
        ):
            client.generate_roundup_script([])

        assert mock_structured_llm.invoke.call_count == 3
