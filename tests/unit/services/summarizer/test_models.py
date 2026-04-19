"""Unit tests for the Summarizer models."""

import pytest
from pydantic import ValidationError

from src.services.summarizer.models import ArticleSummary, CommentsSummary


class TestArticleSummary:
    def test_valid_article_summary(self) -> None:
        summary = ArticleSummary(
            title="Test Title",
            hook="This is why you should care.",
            key_points=["Point one.", "Point two.", "Point three."],
            summary="A full narrative summary of the article.",
        )
        assert summary.title == "Test Title"
        assert summary.hook == "This is why you should care."
        assert len(summary.key_points) == 3
        assert "narrative summary" in summary.summary

    def test_key_points_is_list_of_strings(self) -> None:
        summary = ArticleSummary(
            title="T",
            hook="H",
            key_points=["a", "b"],
            summary="S",
        )
        assert isinstance(summary.key_points, list)
        assert all(isinstance(p, str) for p in summary.key_points)

    def test_missing_required_field_raises(self) -> None:
        with pytest.raises(ValidationError):
            ArticleSummary(  # type: ignore[call-arg]
                hook="H",
                key_points=["a"],
                summary="S",
            )

    def test_empty_key_points_is_valid(self) -> None:
        """Models don't enforce min/max list length — that's the prompt's job."""
        summary = ArticleSummary(
            title="T",
            hook="H",
            key_points=[],
            summary="S",
        )
        assert summary.key_points == []


class TestCommentsSummary:
    def test_valid_comments_summary(self) -> None:
        summary = CommentsSummary(
            story_id=42,
            total_comments_analyzed=100,
            key_insights=["Insight A.", "Insight B.", "Insight C."],
            notable_perspectives=["Contrarian view.", "Expert take."],
            summary="A synthesis of the discussion.",
        )
        assert summary.story_id == 42
        assert summary.total_comments_analyzed == 100
        assert len(summary.key_insights) == 3
        assert len(summary.notable_perspectives) == 2

    def test_story_id_is_int(self) -> None:
        summary = CommentsSummary(
            story_id=1,
            total_comments_analyzed=5,
            key_insights=["a"],
            notable_perspectives=["b"],
            summary="s",
        )
        assert isinstance(summary.story_id, int)

    def test_missing_story_id_raises(self) -> None:
        with pytest.raises(ValidationError):
            CommentsSummary(  # type: ignore[call-arg]
                total_comments_analyzed=5,
                key_insights=["a"],
                notable_perspectives=["b"],
                summary="s",
            )

    def test_zero_comments_analyzed(self) -> None:
        summary = CommentsSummary(
            story_id=1,
            total_comments_analyzed=0,
            key_insights=[],
            notable_perspectives=[],
            summary="No comments to analyze.",
        )
        assert summary.total_comments_analyzed == 0
