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


def test_generate_roundup_script_fallback_after_3_tries() -> None:
    """Test generating a roundup script returns the best attempt after 3 failures."""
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

        # Should not raise ValueError anymore, but return the short script
        result = client.generate_roundup_script([])
        assert result == short_script
        assert mock_structured_llm.invoke.call_count == 3


def test_generate_roundup_script_fallback_if_too_many_turns() -> None:
    """Test generating a roundup script returns the best attempt even
    if too many turns.
    """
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

        # Should return the script instead of raising ValueError
        result = client.generate_roundup_script([])
        assert result == long_turns_script
        assert mock_structured_llm.invoke.call_count == 3


def test_generate_roundup_script_fallback_closest_to_limit() -> None:
    """Test that fallback logic selects the script closest to MAX_WORDS * 1.1."""
    client = ScriptWriterRealClient()

    with patch(
        "src.services.scriptwriter.clients.real_client.get_local_llm"
    ) as mock_get_llm:
        mock_llm = MagicMock()
        mock_structured_llm = MagicMock()
        mock_get_llm.return_value = mock_llm
        mock_llm.with_structured_output.return_value = mock_structured_llm

        max_words = scriptwriter_settings.ROUNDUP_SCRIPT_MAX_WORDS
        max_limit = int(max_words * 1.1)

        # 1. Way too short
        script1 = RoundupScript(dialogue=[DialogueTurn(speaker="H", text="short")])
        # 2. Too long
        script2 = RoundupScript(
            dialogue=[DialogueTurn(speaker="H", text="word " * (max_limit + 100))]
        )
        # 3. Slightly long (closest to limit)
        script3 = RoundupScript(
            dialogue=[DialogueTurn(speaker="H", text="word " * (max_limit + 10))]
        )

        mock_structured_llm.invoke.side_effect = [script1, script2, script3]

        result = client.generate_roundup_script([])
        assert result == script3


def test_generate_roundup_script_fails_if_no_scripts_generated() -> None:
    """Test that ValueError is raised if all attempts fail to return
    any script object.
    """
    client = ScriptWriterRealClient()

    with patch(
        "src.services.scriptwriter.clients.real_client.get_local_llm"
    ) as mock_get_llm:
        mock_llm = MagicMock()
        mock_structured_llm = MagicMock()
        mock_get_llm.return_value = mock_llm
        mock_llm.with_structured_output.return_value = mock_structured_llm

        # All attempts raise exceptions
        mock_structured_llm.invoke.side_effect = RuntimeError("LLM error")

        with pytest.raises(
            ValueError, match="Failed to generate any valid roundup script"
        ):
            client.generate_roundup_script([])

        assert mock_structured_llm.invoke.call_count == 3


def test_generate_story_script_reports_retry_to_tracker(
    article_summary: ArticleSummary, comments_summary: CommentsSummary
) -> None:
    """Test generating a story script reports validation retry reason to the tracker."""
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

        mock_tracker = MagicMock()
        result = client.generate_story_script(
            1, article_summary, comments_summary, tracker=mock_tracker
        )

        assert result == good_script
        mock_tracker.update_status.assert_called_once_with(
            1, "script", "Generating (Attempt 2/3: Too short (2 words))"
        )


def test_generate_roundup_script_reports_retry_to_tracker() -> None:
    """Test generating a roundup script reports validation retry reason to
    the tracker.
    """
    client = ScriptWriterRealClient()

    with patch(
        "src.services.scriptwriter.clients.real_client.get_local_llm"
    ) as mock_get_llm:
        mock_llm = MagicMock()
        mock_structured_llm = MagicMock()
        mock_get_llm.return_value = mock_llm
        mock_llm.with_structured_output.return_value = mock_structured_llm

        min_words = scriptwriter_settings.ROUNDUP_SCRIPT_MIN_WORDS
        short_script = RoundupScript(
            dialogue=[DialogueTurn(speaker="Host", text="too short")]
        )
        good_script = RoundupScript(
            dialogue=[DialogueTurn(speaker="Host", text="word " * min_words)]
        )
        mock_structured_llm.invoke.side_effect = [short_script, good_script]

        mock_tracker = MagicMock()
        result = client.generate_roundup_script([], tracker=mock_tracker)

        assert result == good_script
        mock_tracker.update_roundup_status.assert_called_once_with(
            "script", "Generating (Attempt 2/3: Too short (2 words))"
        )
