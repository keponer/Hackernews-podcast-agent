"""Unit tests for the scriptwriter client factory and mock features."""

from unittest.mock import patch

from src.config.scriptwriter_settings import scriptwriter_settings
from src.services.scriptwriter.clients.client import get_client
from src.services.scriptwriter.clients.mock_client import ScriptWriterMockClient
from src.services.scriptwriter.clients.real_client import ScriptWriterRealClient
from src.services.scriptwriter.models import PodcastScript
from src.services.summarizer.models import ArticleSummary, CommentsSummary


@patch.object(scriptwriter_settings, "MOCK_SCRIPTWRITER_SERVICES", True)
def test_get_client_returns_mock() -> None:
    """Test get_client returns mock client when MOCK_SCRIPTWRITER_SERVICES is true."""
    client = get_client()
    assert isinstance(client, ScriptWriterMockClient)


@patch.object(scriptwriter_settings, "MOCK_SCRIPTWRITER_SERVICES", False)
def test_get_client_returns_real() -> None:
    """Test get_client returns real client when MOCK_SCRIPTWRITER_SERVICES is false."""
    client = get_client()
    assert isinstance(client, ScriptWriterRealClient)


def test_mock_client_generate_story_script() -> None:
    """Test the mock client returns a deterministic story script."""
    client = ScriptWriterMockClient()
    article = ArticleSummary(
        title="Test Title",
        hook="Hook.",
        key_points=[],
        summary="Summ",
    )
    comments = CommentsSummary(
        story_id=1,
        total_comments_analyzed=1,
        key_insights=[],
        notable_perspectives=[],
        summary="Summ",
    )

    script = client.generate_story_script(123, article, comments)

    assert script.story_id == 123
    assert script.title == "Test Title"
    assert len(script.dialogue) == 2


def test_mock_client_generate_roundup_script() -> None:
    """Test the mock client returns a deterministic roundup script."""
    client = ScriptWriterMockClient()
    scripts = [
        PodcastScript(story_id=1, title="A", dialogue=[]),
        PodcastScript(story_id=2, title="B", dialogue=[]),
    ]

    script = client.generate_roundup_script(scripts)

    assert len(script.dialogue) == 2
