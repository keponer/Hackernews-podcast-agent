"""Unit tests for SummarizerRealClient — LLM calls are mocked."""

from unittest.mock import MagicMock, patch

import pytest

from src.config.summarizer_settings import summarizer_settings
from src.services.summarizer.clients.real_client import SummarizerRealClient
from src.services.summarizer.models import ArticleSummary, CommentsSummary


@pytest.fixture
def client() -> SummarizerRealClient:
    return SummarizerRealClient()


@pytest.fixture
def mock_article_summary() -> ArticleSummary:
    return ArticleSummary(
        title="Test Article",
        hook="This is why it matters.",
        key_points=["Point one.", "Point two.", "Point three."],
        summary="A full narrative summary.",
    )


@pytest.fixture
def mock_comments_summary() -> CommentsSummary:
    return CommentsSummary(
        story_id=42,
        total_comments_analyzed=10,
        key_insights=["Insight A.", "Insight B.", "Insight C."],
        notable_perspectives=["Contrarian view.", "Expert take."],
        summary="A synthesis of the discussion.",
    )


class TestSummarizerRealClientArticle:
    @patch("src.services.summarizer.clients.real_client.get_local_llm")
    def test_summarize_article_returns_article_summary(
        self,
        mock_get_llm: MagicMock,
        client: SummarizerRealClient,
        mock_article_summary: ArticleSummary,
    ) -> None:
        mock_llm = MagicMock()
        mock_structured = MagicMock()
        mock_structured.invoke.return_value = mock_article_summary
        mock_llm.with_structured_output.return_value = mock_structured
        mock_get_llm.return_value = mock_llm

        result = client.summarize_article(title="Test Article", text="Some text.")

        assert isinstance(result, ArticleSummary)
        assert result.title == "Test Article"
        mock_get_llm.assert_called_once_with(
            temperature=0.7, max_tokens=summarizer_settings.SUMMARY_MAX_TOKENS
        )
        mock_llm.with_structured_output.assert_called_once_with(ArticleSummary)
        mock_structured.invoke.assert_called_once()

    @patch("src.services.summarizer.clients.real_client.get_local_llm")
    def test_summarize_article_propagates_llm_exception(
        self,
        mock_get_llm: MagicMock,
        client: SummarizerRealClient,
    ) -> None:
        mock_llm = MagicMock()
        mock_structured = MagicMock()
        mock_structured.invoke.side_effect = RuntimeError("LLM unavailable")
        mock_llm.with_structured_output.return_value = mock_structured
        mock_get_llm.return_value = mock_llm

        with pytest.raises(RuntimeError, match="after 3 attempts"):
            client.summarize_article(title="T", text="X")
        assert mock_structured.invoke.call_count == 3

    @patch("src.services.summarizer.clients.real_client.get_local_llm")
    def test_summarize_article_retries_and_succeeds(
        self,
        mock_get_llm: MagicMock,
        client: SummarizerRealClient,
        mock_article_summary: ArticleSummary,
    ) -> None:
        mock_llm = MagicMock()
        mock_structured = MagicMock()
        # Fail twice, succeed on 3rd attempt
        mock_structured.invoke.side_effect = [
            RuntimeError("Fail 1"),
            RuntimeError("Fail 2"),
            mock_article_summary,
        ]
        mock_llm.with_structured_output.return_value = mock_structured
        mock_get_llm.return_value = mock_llm

        result = client.summarize_article(title="Test", text="X")

        assert result == mock_article_summary
        assert mock_structured.invoke.call_count == 3

    @patch("src.services.summarizer.clients.real_client.get_local_llm")
    def test_summarize_article_retries_on_none_result(
        self,
        mock_get_llm: MagicMock,
        client: SummarizerRealClient,
        mock_article_summary: ArticleSummary,
    ) -> None:
        mock_llm = MagicMock()
        mock_structured = MagicMock()
        # None once, then success
        mock_structured.invoke.side_effect = [None, mock_article_summary]
        mock_llm.with_structured_output.return_value = mock_structured
        mock_get_llm.return_value = mock_llm

        result = client.summarize_article(title="Test", text="X")

        assert result == mock_article_summary
        assert mock_structured.invoke.call_count == 2

    @patch("src.services.summarizer.clients.real_client.get_local_llm")
    def test_summarize_article_retries_on_empty_fields(
        self,
        mock_get_llm: MagicMock,
        client: SummarizerRealClient,
        mock_article_summary: ArticleSummary,
    ) -> None:
        mock_llm = MagicMock()
        mock_structured = MagicMock()
        # Invalid (empty hook) once, then success
        invalid_summary = mock_article_summary.model_copy(update={"hook": ""})
        mock_structured.invoke.side_effect = [invalid_summary, mock_article_summary]
        mock_llm.with_structured_output.return_value = mock_structured
        mock_get_llm.return_value = mock_llm

        result = client.summarize_article(title="Test", text="X")

        assert result == mock_article_summary
        assert mock_structured.invoke.call_count == 2

    @patch("src.services.summarizer.clients.real_client.get_local_llm")
    def test_summarize_article_reports_retry_to_tracker(
        self,
        mock_get_llm: MagicMock,
        client: SummarizerRealClient,
        mock_article_summary: ArticleSummary,
    ) -> None:
        mock_llm = MagicMock()
        mock_structured = MagicMock()
        mock_structured.invoke.side_effect = [
            RuntimeError("Fail 1"),
            mock_article_summary,
        ]
        mock_llm.with_structured_output.return_value = mock_structured
        mock_get_llm.return_value = mock_llm

        mock_tracker = MagicMock()
        result = client.summarize_article(
            title="Test", text="X", story_id=123, tracker=mock_tracker
        )

        assert result == mock_article_summary
        mock_tracker.update_status.assert_called_once_with(
            123, "summary", "Summarizing (Attempt 2/3: Fail 1)"
        )


class TestSummarizerRealClientComments:
    @patch("src.services.summarizer.clients.real_client.get_local_llm")
    def test_summarize_comments_returns_comments_summary(
        self,
        mock_get_llm: MagicMock,
        client: SummarizerRealClient,
        mock_comments_summary: CommentsSummary,
    ) -> None:
        mock_llm = MagicMock()
        mock_structured = MagicMock()
        mock_structured.invoke.return_value = mock_comments_summary
        mock_llm.with_structured_output.return_value = mock_structured
        mock_get_llm.return_value = mock_llm

        result = client.summarize_comments(story_id=42, comments_text="Comments.")

        assert isinstance(result, CommentsSummary)
        assert result.story_id == 42
        mock_get_llm.assert_called_once_with(
            temperature=0.7, max_tokens=summarizer_settings.SUMMARY_MAX_TOKENS
        )
        mock_llm.with_structured_output.assert_called_once_with(CommentsSummary)
        mock_structured.invoke.assert_called_once()

    @patch("src.services.summarizer.clients.real_client.get_local_llm")
    def test_summarize_comments_propagates_llm_exception(
        self,
        mock_get_llm: MagicMock,
        client: SummarizerRealClient,
    ) -> None:
        mock_llm = MagicMock()
        mock_structured = MagicMock()
        mock_structured.invoke.side_effect = RuntimeError("LLM unavailable")
        mock_llm.with_structured_output.return_value = mock_structured
        mock_get_llm.return_value = mock_llm

        with pytest.raises(RuntimeError, match="after 3 attempts"):
            client.summarize_comments(story_id=1, comments_text="x")
        assert mock_structured.invoke.call_count == 3

    @patch("src.services.summarizer.clients.real_client.get_local_llm")
    def test_summarize_comments_retries_and_succeeds(
        self,
        mock_get_llm: MagicMock,
        client: SummarizerRealClient,
        mock_comments_summary: CommentsSummary,
    ) -> None:
        mock_llm = MagicMock()
        mock_structured = MagicMock()
        # Fail once, succeed on 2nd attempt
        mock_structured.invoke.side_effect = [
            RuntimeError("Transient"),
            mock_comments_summary,
        ]
        mock_llm.with_structured_output.return_value = mock_structured
        mock_get_llm.return_value = mock_llm

        result = client.summarize_comments(story_id=1, comments_text="x")

        assert result == mock_comments_summary
        assert mock_structured.invoke.call_count == 2

    @patch("src.services.summarizer.clients.real_client.get_local_llm")
    def test_summarize_comments_retries_on_none_result(
        self,
        mock_get_llm: MagicMock,
        client: SummarizerRealClient,
        mock_comments_summary: CommentsSummary,
    ) -> None:
        mock_llm = MagicMock()
        mock_structured = MagicMock()
        # None once, then success
        mock_structured.invoke.side_effect = [None, mock_comments_summary]
        mock_llm.with_structured_output.return_value = mock_structured
        mock_get_llm.return_value = mock_llm

        result = client.summarize_comments(story_id=1, comments_text="x")

        assert result == mock_comments_summary
        assert mock_structured.invoke.call_count == 2

    @patch("src.services.summarizer.clients.real_client.get_local_llm")
    def test_summarize_comments_retries_on_empty_fields(
        self,
        mock_get_llm: MagicMock,
        client: SummarizerRealClient,
        mock_comments_summary: CommentsSummary,
    ) -> None:
        mock_llm = MagicMock()
        mock_structured = MagicMock()
        # Invalid (empty summary) once, then success
        invalid_summary = mock_comments_summary.model_copy(update={"summary": ""})
        mock_structured.invoke.side_effect = [invalid_summary, mock_comments_summary]
        mock_llm.with_structured_output.return_value = mock_structured
        mock_get_llm.return_value = mock_llm

        result = client.summarize_comments(story_id=1, comments_text="x")

        assert result == mock_comments_summary
        assert mock_structured.invoke.call_count == 2

    @patch("src.services.summarizer.clients.real_client.get_local_llm")
    def test_summarize_comments_reports_retry_to_tracker(
        self,
        mock_get_llm: MagicMock,
        client: SummarizerRealClient,
        mock_comments_summary: CommentsSummary,
    ) -> None:
        mock_llm = MagicMock()
        mock_structured = MagicMock()
        mock_structured.invoke.side_effect = [
            RuntimeError("Fail comments"),
            mock_comments_summary,
        ]
        mock_llm.with_structured_output.return_value = mock_structured
        mock_get_llm.return_value = mock_llm

        mock_tracker = MagicMock()
        result = client.summarize_comments(
            story_id=42, comments_text="x", tracker=mock_tracker
        )

        assert result == mock_comments_summary
        mock_tracker.update_status.assert_called_once_with(
            42, "summary", "Summarizing Comments (Attempt 2/3: Fail comments)"
        )

    @patch("src.services.summarizer.clients.real_client.get_reduction_strategy")
    @patch("src.services.summarizer.clients.real_client.get_local_llm")
    def test_summarize_article_uses_reduction_strategy(
        self,
        mock_get_llm: MagicMock,
        mock_get_strategy: MagicMock,
        client: SummarizerRealClient,
        mock_article_summary: ArticleSummary,
    ) -> None:
        mock_strategy = MagicMock()
        mock_strategy.reduce.return_value = "Reduced Text"
        mock_get_strategy.return_value = mock_strategy

        mock_llm = MagicMock()
        mock_structured = MagicMock()
        mock_structured.invoke.return_value = mock_article_summary
        mock_llm.with_structured_output.return_value = mock_structured
        mock_get_llm.return_value = mock_llm

        client.summarize_article(title="Test", text="Very long text")

        mock_get_strategy.assert_called_once()
        mock_strategy.reduce.assert_called_once_with(
            "Very long text", max_tokens=summarizer_settings.SUMMARY_MAX_INPUT_TOKENS
        )

    @patch("src.services.summarizer.clients.real_client.get_reduction_strategy")
    @patch("src.services.summarizer.clients.real_client.get_local_llm")
    def test_summarize_article_removes_urls(
        self,
        mock_get_llm: MagicMock,
        mock_get_strategy: MagicMock,
        client: SummarizerRealClient,
        mock_article_summary: ArticleSummary,
    ) -> None:
        mock_strategy = MagicMock()
        mock_strategy.reduce.return_value = "Processed"
        mock_get_strategy.return_value = mock_strategy

        mock_llm = MagicMock()
        mock_structured = MagicMock()
        mock_structured.invoke.return_value = mock_article_summary
        mock_llm.with_structured_output.return_value = mock_structured
        mock_get_llm.return_value = mock_llm

        text_with_urls = "Read [this](https://link.com) and visit http://site.com."
        client.summarize_article(title="Test", text=text_with_urls)

        # Should have removed URLs before reduction
        # "[this](https://link.com)" -> "this"
        # "http://site.com" -> ""
        expected_text = "Read this and visit ."
        mock_strategy.reduce.assert_called_once_with(
            expected_text, max_tokens=summarizer_settings.SUMMARY_MAX_INPUT_TOKENS
        )
