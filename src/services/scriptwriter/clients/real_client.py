"""Real LLM-powered implementation of ScriptWriterClient.

Calls the local LLM server via the OpenAI-compatible endpoint to produce
podcast-ready scripts. Prompt constraints are read from ScriptWriterSettings
so they can be tuned via environment variables.
"""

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

        Args:
            story_id: The HN story ID.
            article_summary: The ArticleSummary object.
            comments_summary: The CommentsSummary object.

        Returns:
            PodcastScript containing conversational dialogue.

        Raises:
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

        try:
            result = structured_llm.invoke(prompt)
            logger.info(
                "Story script result for %d: %s",
                story_id,
                result.model_dump_json(),  # type: ignore[union-attr]
            )
        except Exception:
            logger.error(
                "Failed to generate script for story %d", story_id, exc_info=True
            )
            raise

        logger.info("Story script generation complete for story %d", story_id)
        return result  # type: ignore[return-value]

    def generate_roundup_script(
        self, story_scripts: list[PodcastScript]
    ) -> RoundupScript:
        """Generate a weekly roundup script using the local LLM.

        Args:
            story_scripts: The list of completed single-story scripts.

        Returns:
            RoundupScript containing the aggregated, fast-paced recap.

        Raises:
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

        try:
            result = structured_llm.invoke(prompt)
            logger.info(
                "Roundup script result: %s",
                result.model_dump_json(),  # type: ignore[union-attr]
            )
        except Exception:
            logger.error("Failed to generate weekly roundup script", exc_info=True)
            raise

        logger.info("Weekly roundup script generation complete")
        return result  # type: ignore[return-value]
