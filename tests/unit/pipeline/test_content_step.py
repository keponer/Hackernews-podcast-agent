"""Unit tests for the content collection step of the pipeline."""

from unittest.mock import Mock

import pytest

from src.pipeline.content_step import collect_content
from src.tools.hackernews.models import Comment, Story
from src.tools.scraper.models import ArticleContent


@pytest.fixture
def mock_story() -> Story:
    return Story(
        id=1,
        title="Test Story",
        url="http://example.com/test",
        score=100,
        by="author",
        type="story",
        descendants=0,
    )


@pytest.fixture
def mock_article() -> ArticleContent:
    return ArticleContent(url="http://example.com/test", title="Test", text="Body")


@pytest.fixture
def mock_comment() -> Comment:
    return Comment(id=2, text="Great post", by="author", parent=1)


def test_collect_content_success(
    mocker: Mock, mock_story: Story, mock_article: ArticleContent, mock_comment: Comment
) -> None:
    mocker.patch(
        "src.pipeline.content_step.fetch_weekly_stories"
    ).invoke.return_value = [mock_story]
    mocker.patch("src.pipeline.content_step.scrape_article").invoke.return_value = (
        mock_article
    )
    mocker.patch("src.pipeline.content_step.fetch_comments").invoke.return_value = [
        mock_comment
    ]

    results = collect_content(1)

    assert len(results) == 1
    assert results[0].story == mock_story
    assert results[0].article == mock_article
    assert results[0].comments == [mock_comment]


def test_collect_content_fetch_stories_failure(mocker: Mock) -> None:
    mocker.patch(
        "src.pipeline.content_step.fetch_weekly_stories"
    ).invoke.side_effect = Exception("API Down")

    results = collect_content(1)

    assert len(results) == 0


def test_collect_content_partial_failure(mocker: Mock, mock_story: Story) -> None:
    """Test that a failing scrape or comment fetch doesn't halt the pipeline."""
    mocker.patch(
        "src.pipeline.content_step.fetch_weekly_stories"
    ).invoke.return_value = [mock_story]
    mocker.patch("src.pipeline.content_step.scrape_article").invoke.side_effect = (
        Exception("Scrape error")
    )
    mocker.patch("src.pipeline.content_step.fetch_comments").invoke.side_effect = (
        Exception("Comment error")
    )

    results = collect_content(1)

    # Should still process the story, just with missing parts
    assert len(results) == 1
    assert results[0].story == mock_story
    assert results[0].article is None
    assert results[0].comments == []
