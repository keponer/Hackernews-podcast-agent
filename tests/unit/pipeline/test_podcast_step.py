"""Unit tests for the podcast generation step of the pipeline."""

from unittest.mock import Mock

import pytest

from src.pipeline.models import StoryContent
from src.pipeline.podcast_step import generate_podcasts
from src.services.hackernews.models import Comment, Story
from src.services.scraper.models import ArticleContent
from src.services.scriptwriter.models import DialogueTurn, PodcastScript, RoundupScript
from src.services.summarizer.models import ArticleSummary, CommentsSummary


@pytest.fixture
def mock_story_content() -> StoryContent:
    story = Story(
        id=1,
        title="Test Story",
        url="http://example.com",
        by="author",
        type="story",
        score=100,
        descendants=1,
    )
    article = ArticleContent(url="http://example.com", title="Test", text="Body")
    comment = Comment(id=2, text="Great", by="user", parent=1)
    return StoryContent(story=story, article=article, comments=[comment])


@pytest.fixture
def mock_article_summary() -> ArticleSummary:
    return ArticleSummary(
        title="Test Story", hook="Hook", key_points=["Point"], summary="Narrative"
    )


@pytest.fixture
def mock_comments_summary() -> CommentsSummary:
    return CommentsSummary(
        story_id=1,
        total_comments_analyzed=1,
        key_insights=["Insight"],
        notable_perspectives=["1"],
        summary="Summary",
    )


@pytest.fixture
def mock_podcast_script() -> PodcastScript:
    return PodcastScript(
        story_id=1,
        title="Test",
        dialogue=[DialogueTurn(speaker="Host", text="Hello")],
    )


@pytest.fixture
def mock_roundup_script() -> RoundupScript:
    return RoundupScript(dialogue=[DialogueTurn(speaker="Host", text="Welcome")])


def test_generate_podcasts_success(
    mocker: Mock,
    mock_story_content: StoryContent,
    mock_article_summary: ArticleSummary,
    mock_comments_summary: CommentsSummary,
    mock_podcast_script: PodcastScript,
    mock_roundup_script: RoundupScript,
) -> None:
    mocker.patch("src.pipeline.podcast_step.summarize_article").return_value = (
        mock_article_summary
    )
    mocker.patch("src.pipeline.podcast_step.summarize_comments").return_value = (
        mock_comments_summary
    )
    mocker.patch("src.pipeline.podcast_step.generate_story_script").return_value = (
        mock_podcast_script
    )
    mocker.patch("src.pipeline.podcast_step.generate_roundup_script").return_value = (
        mock_roundup_script
    )

    result = generate_podcasts([mock_story_content])

    assert len(result.story_scripts) == 1
    assert result.story_scripts[0] == mock_podcast_script
    assert result.roundup_script == mock_roundup_script
    assert result.story_summaries == {1: "Hook"}


def test_generate_podcasts_no_scripts_fails(
    mocker: Mock, mock_story_content: StoryContent
) -> None:
    # Ensure summarization is also mocked to avoid real LLM calls
    mocker.patch("src.pipeline.podcast_step.summarize_article")
    mocker.patch("src.pipeline.podcast_step.summarize_comments")

    # If LLM crashes entirely on generation, it should skip it.
    mocker.patch("src.pipeline.podcast_step.generate_story_script").side_effect = (
        Exception("LLM Error")
    )

    with pytest.raises(RuntimeError):
        generate_podcasts([mock_story_content])


def test_generate_podcasts_llm_summarize_crash_recovers(
    mocker: Mock,
    mock_story_content: StoryContent,
    mock_article_summary: ArticleSummary,
    mock_podcast_script: PodcastScript,
    mock_roundup_script: RoundupScript,
) -> None:
    """Test what happens if summarize_comments fails but script gen continues."""
    mocker.patch("src.pipeline.podcast_step.summarize_article").return_value = (
        mock_article_summary
    )
    mocker.patch("src.pipeline.podcast_step.summarize_comments").side_effect = (
        Exception("LLM Crash")
    )
    mocker.patch("src.pipeline.podcast_step.generate_story_script").return_value = (
        mock_podcast_script
    )
    mocker.patch("src.pipeline.podcast_step.generate_roundup_script").return_value = (
        mock_roundup_script
    )

    # Summary fails, comment summary defaults to None.
    # It skips calling generate_story_script because of the condition.
    # The implementation logs error, and `comments_summary` is None.
    # So `generate_story_script` does NOT get called for this story.

    with pytest.raises(RuntimeError):
        # Since the ONLY story script fails, roundup fails, halting pipeline.
        generate_podcasts([mock_story_content])
