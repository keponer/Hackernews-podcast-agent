"""Unit tests for the scriptwriter service functions."""

from unittest.mock import MagicMock, patch

from src.services.scriptwriter.models import DialogueTurn, PodcastScript, RoundupScript
from src.services.scriptwriter.service import (
    generate_roundup_script,
    generate_story_script,
)
from src.services.summarizer.models import ArticleSummary, CommentsSummary


@patch("src.services.scriptwriter.service.get_client")
def test_generate_story_script(mock_get_client: MagicMock) -> None:
    """Test that the story script service delegates to the client."""
    mock_client = MagicMock()
    mock_get_client.return_value = mock_client

    expected_script = PodcastScript(
        story_id=1,
        title="Test Story",
        dialogue=[DialogueTurn(speaker="Host", text="Test")],
    )
    mock_client.generate_story_script.return_value = expected_script

    article = ArticleSummary(
        title="Test Story", hook="Hook", key_points=[], summary="Summ"
    )
    comments = CommentsSummary(
        story_id=1,
        total_comments_analyzed=1,
        key_insights=[],
        notable_perspectives=[],
        summary="",
    )

    result = generate_story_script(
        story_id=1, article_summary=article, comments_summary=comments
    )

    assert result == expected_script
    mock_client.generate_story_script.assert_called_once_with(
        1, article, comments, tracker=None
    )


@patch("src.services.scriptwriter.service.get_client")
def test_generate_roundup_script(mock_get_client: MagicMock) -> None:
    """Test that the roundup script service delegates to the client."""
    mock_client = MagicMock()
    mock_get_client.return_value = mock_client

    expected_script = RoundupScript(
        dialogue=[DialogueTurn(speaker="Host", text="Test")]
    )
    mock_client.generate_roundup_script.return_value = expected_script

    scripts = [
        PodcastScript(story_id=1, title="A", dialogue=[]),
        PodcastScript(story_id=2, title="B", dialogue=[]),
    ]

    result = generate_roundup_script(story_scripts=scripts)

    assert result == expected_script
    mock_client.generate_roundup_script.assert_called_once_with(scripts, tracker=None)
