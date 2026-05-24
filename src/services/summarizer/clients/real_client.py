"""Real LLM-powered implementation of SummarizerClient.

Calls the local LLM server (llama.cpp / LM Studio) via the OpenAI-compatible
endpoint to produce podcast-ready summaries. Prompt constraints are read from
SummarizerSettings so they can be tuned via environment variables.
"""

import typing

from src.config.summarizer_settings import summarizer_settings
from src.prompts.summarizer import (
    get_article_summary_prompt,
    get_comments_summary_prompt,
)
from src.services.scriptwriter.text_processor import TextPreProcessor
from src.services.summarizer.clients.client import SummarizerClient
from src.services.summarizer.models import ArticleSummary, CommentsSummary
from src.services.summarizer.strategies.factory import get_reduction_strategy
from src.utils.llm import get_local_llm
from src.utils.logger import get_logger

logger = get_logger(__name__)


class SummarizerRealClient(SummarizerClient):
    """Calls the local LLM server to produce podcast-ready summaries.

    Uses LangChain's with_structured_output() to get typed, validated
    Pydantic objects directly from the LLM response.
    """

    def summarize_article(
        self,
        title: str,
        text: str,
        story_id: int | None = None,
        tracker: typing.Any = None,
    ) -> ArticleSummary:
        """Summarize an article using the local LLM.

        The input text is pre-processed (e.g., URLs removed) and then
        reduced according to the configured reduction strategy before
        being passed to the LLM.

        Args:
            title: The article title.
            text: The full article text.
            story_id: Optional HN story ID.
            tracker: Optional progress tracker dashboard.

        Returns:
            ArticleSummary with hook, key points, and narrative summary.

        Raises:
            Exception: If the LLM call fails or returns malformed output.
        """
        logger.info("Summarizing article: '%s'", title)

        # Pre-process text (e.g. remove URLs)
        processed_text = TextPreProcessor.process(text)

        strategy = get_reduction_strategy(
            summarizer_settings.SUMMARY_REDUCTION_STRATEGY
        )
        safe_text = strategy.reduce(
            processed_text, max_tokens=summarizer_settings.SUMMARY_MAX_INPUT_TOKENS
        )

        prompt = get_article_summary_prompt(summarizer_settings, title, safe_text)
        logger.info("Article summary prompt: %s", prompt)

        llm = get_local_llm(
            temperature=0.7, max_tokens=summarizer_settings.SUMMARY_MAX_TOKENS
        )
        structured_llm = llm.with_structured_output(ArticleSummary)

        reason = ""
        for attempt in range(3):
            if tracker and story_id and attempt > 0:
                reason_suffix = f": {reason}" if reason else ""
                tracker.update_status(
                    story_id,
                    "summary",
                    f"Summarizing (Attempt {attempt + 1}/3{reason_suffix})",
                )

            try:
                raw_result = structured_llm.invoke(prompt)
                if not raw_result:
                    raise ValueError("LLM returned empty result")

                result = typing.cast(ArticleSummary, raw_result)

                # Check for empty required fields (hallucinations)
                if not result.hook or not result.summary or not result.key_points:
                    raise ValueError("Empty required fields")

                logger.info("Article summary result: %s", result.model_dump_json())
                logger.info("Article summary complete: '%s'", title)
                return result
            except Exception as e:
                reason = str(e)
                logger.warning(
                    "Attempt %d: Failed to summarize article '%s': %s",
                    attempt + 1,
                    title,
                    e,
                    exc_info=True,
                )

        logger.error("Failed to summarize article '%s' after 3 attempts", title)
        raise RuntimeError(f"Failed to summarize article '{title}' after 3 attempts")

    def summarize_comments(
        self, story_id: int, comments_text: str, tracker: typing.Any = None
    ) -> CommentsSummary:
        """Distill insights from a story's comment thread using the local LLM.

        Args:
            story_id: The HN story ID.
            comments_text: The concatenated comment text to distill.
            tracker: Optional progress tracker dashboard.

        Returns:
            CommentsSummary with key insights, perspectives, and synthesis.

        Raises:
            Exception: If the LLM call fails or returns malformed output.
        """
        logger.info("Summarizing comments for story %d", story_id)

        strategy = get_reduction_strategy(
            summarizer_settings.SUMMARY_REDUCTION_STRATEGY
        )
        safe_comments = strategy.reduce(
            comments_text, max_tokens=summarizer_settings.SUMMARY_MAX_INPUT_TOKENS
        )

        prompt = get_comments_summary_prompt(
            summarizer_settings, story_id, safe_comments
        )
        logger.info("Comments summary prompt (story id %d): %s", story_id, prompt)

        llm = get_local_llm(
            temperature=0.7, max_tokens=summarizer_settings.SUMMARY_MAX_TOKENS
        )
        structured_llm = llm.with_structured_output(CommentsSummary)

        reason = ""
        for attempt in range(3):
            if tracker and attempt > 0:
                reason_suffix = f": {reason}" if reason else ""
                tracker.update_status(
                    story_id,
                    "summary",
                    f"Summarizing Comments (Attempt {attempt + 1}/3{reason_suffix})",
                )

            try:
                raw_result = structured_llm.invoke(prompt)
                if not raw_result:
                    raise ValueError("LLM returned empty result")

                result = typing.cast(CommentsSummary, raw_result)

                # Check for empty required fields (hallucinations)
                if not result.summary or not result.key_insights:
                    raise ValueError("Empty required fields")

                logger.info(
                    "Comments summary result (story id %d): %s",
                    story_id,
                    result.model_dump_json(),
                )
                logger.info("Comments summary complete for story %d", story_id)
                return result
            except Exception as e:
                reason = str(e)
                logger.warning(
                    "Attempt %d: Failed to summarize comments for story %d: %s",
                    attempt + 1,
                    story_id,
                    e,
                    exc_info=True,
                )

        logger.error(
            "Failed to summarize comments for story %d after 3 attempts", story_id
        )
        raise RuntimeError(
            f"Failed to summarize comments for story {story_id} after 3 attempts"
        )
