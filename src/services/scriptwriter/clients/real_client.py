"""Real LLM-powered implementation of ScriptWriterClient.

Calls the local LLM server via the OpenAI-compatible endpoint to produce
podcast-ready scripts. Prompt constraints are read from ScriptWriterSettings
so they can be tuned via environment variables.
"""

import typing

from src.config.scriptwriter_settings import scriptwriter_settings
from src.prompts.scriptwriter import (
    get_roundup_script_prompt,
    get_story_script_prompt,
)
from src.services.scriptwriter.clients.client import ScriptWriterClient
from src.services.scriptwriter.models import PodcastScript, RoundupScript
from src.services.summarizer.models import ArticleSummary, CommentsSummary
from src.utils.llm import get_local_llm
from src.utils.logger import get_logger

logger = get_logger(__name__)


class ScriptWriterRealClient(ScriptWriterClient):
    """Calls the local LLM server to produce podcast scripts.

    Uses LangChain's with_structured_output() to get typed, validated
    Pydantic objects directly from the LLM response.
    """

    def generate_story_script(
        self,
        story_id: int,
        article_summary: ArticleSummary,
        comments_summary: CommentsSummary,
    ) -> PodcastScript:
        """Generate a story script using the local LLM.

        This method will retry generation up to 3 times if the resulting script
        does not meet the minimum word count configured in settings.

        Args:
            story_id: The HN story ID.
            article_summary: The ArticleSummary object.
            comments_summary: The CommentsSummary object.

        Returns:
            PodcastScript containing conversational dialogue.

        Raises:
            ValueError: If the script fails to meet the minimum word count after
                3 attempts.
            Exception: If the LLM call fails or returns malformed output.
        """
        logger.info("Generating story script for story %d", story_id)

        prompt = get_story_script_prompt(
            scriptwriter_settings, article_summary, comments_summary
        )
        logger.info("Story script prompt for %d: %s", story_id, prompt)

        llm = get_local_llm(
            temperature=0.7, max_tokens=scriptwriter_settings.SCRIPTWRITER_MAX_TOKENS
        )
        structured_llm = llm.with_structured_output(PodcastScript)

        max_turns_allowed = scriptwriter_settings.STORY_SCRIPT_MAX_TURNS + 5
        for attempt in range(3):
            try:
                raw_result = structured_llm.invoke(prompt)

                if not raw_result:
                    raise ValueError("LLM returned None or empty result")

                result = typing.cast(PodcastScript, raw_result)

                total_words = sum(len(turn.text.split()) for turn in result.dialogue)

                # Check for empty fields/turns
                has_empty_turns = any(
                    not turn.speaker or not turn.text for turn in result.dialogue
                )

                if (
                    total_words >= scriptwriter_settings.STORY_SCRIPT_MIN_WORDS
                    and len(result.dialogue) <= max_turns_allowed
                    and result.title
                    and not has_empty_turns
                ):
                    logger.info(
                        "Story script result for %d: %s",
                        story_id,
                        result.model_dump_json(),
                    )
                    logger.info(
                        "Story script generation complete for story %d", story_id
                    )
                    return result
                logger.warning(
                    "Attempt %d: Generated script for story %d is too short "
                    "(%d words). Retrying...",
                    attempt + 1,
                    story_id,
                    total_words,
                )
            except Exception as e:
                logger.warning(
                    "Attempt %d: Failed to generate script for story %d: %s",
                    attempt + 1,
                    story_id,
                    e,
                    exc_info=True,
                )

        logger.error(
            "Failed to generate script for story %d after 3 attempts", story_id
        )
        raise ValueError(
            f"Failed to generate valid script for story {story_id} after 3 attempts"
        )

    def generate_roundup_script(
        self, story_scripts: list[PodcastScript]
    ) -> RoundupScript:
        """Generate a weekly roundup script using the local LLM.

        This method will retry generation up to 3 times if the resulting script
        does not meet the minimum word count or exceeds the maximum turn count
        (+5 buffer) configured in settings.

        Args:
            story_scripts: The list of completed single-story scripts.

        Returns:
            RoundupScript containing the aggregated, fast-paced recap.

        Raises:
            ValueError: If the script fails to meet validation constraints after
                3 attempts.
            Exception: If the LLM call fails or returns malformed output.
        """
        logger.info(
            "Generating weekly roundup script for %d stories", len(story_scripts)
        )

        prompt = get_roundup_script_prompt(scriptwriter_settings, story_scripts)
        logger.info("Roundup script prompt: %s", prompt)

        llm = get_local_llm(
            temperature=0.7, max_tokens=scriptwriter_settings.SCRIPTWRITER_MAX_TOKENS
        )
        structured_llm = llm.with_structured_output(RoundupScript)

        attempts: list[tuple[RoundupScript, int]] = []

        min_words = scriptwriter_settings.ROUNDUP_SCRIPT_MIN_WORDS
        max_words_limit = int(scriptwriter_settings.ROUNDUP_SCRIPT_MAX_WORDS * 1.1)
        max_turns_allowed = scriptwriter_settings.ROUNDUP_SCRIPT_MAX_TURNS + 5

        for attempt in range(3):
            try:
                raw_result = structured_llm.invoke(prompt)

                if not raw_result:
                    raise ValueError("LLM returned None or empty result")

                result = typing.cast(RoundupScript, raw_result)

                total_words = sum(len(turn.text.split()) for turn in result.dialogue)
                total_turns = len(result.dialogue)

                # Check for empty fields/turns
                has_empty_turns = any(
                    not turn.speaker or not turn.text for turn in result.dialogue
                )

                attempts.append((result, total_words))

                if (
                    min_words <= total_words <= max_words_limit
                    and total_turns <= max_turns_allowed
                    and not has_empty_turns
                ):
                    logger.info(
                        "Roundup script result: %s",
                        result.model_dump_json(),
                    )
                    logger.info("Weekly roundup script generation complete")
                    return result

                logger.warning(
                    "Attempt %d: Generated roundup script validation failed "
                    "(%d words, %d turns). Ideal range: (%d-%d words, max %d turns). "
                    "Retrying...",
                    attempt + 1,
                    total_words,
                    total_turns,
                    min_words,
                    max_words_limit,
                    max_turns_allowed,
                )
            except Exception as e:
                logger.warning(
                    "Attempt %d: Failed to generate weekly roundup script: %s",
                    attempt + 1,
                    e,
                    exc_info=True,
                )

        if not attempts:
            raise ValueError(
                "Failed to generate any valid roundup script after 3 attempts"
            )

        # Fallback: return the one closest to the max words limit
        best_script, best_words = min(
            attempts, key=lambda x: abs(x[1] - max_words_limit)
        )
        logger.warning(
            "None of the %d attempts were within the ideal range. "
            "Returning the script closest to the max word limit (%d words).",
            len(attempts),
            best_words,
        )
        return best_script
