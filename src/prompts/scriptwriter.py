"""Prompt templates for the Script Writer tool.

All sizing constraints (turn counts, word counts) are read from
ScriptWriterSettings at call time, so they can be tuned via environment
variables without any code changes.
See src/config/scriptwriter_settings.py for the available knobs.
"""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

from src.tools.scriptwriter.models import PodcastScript
from src.tools.summarizer.models import ArticleSummary, CommentsSummary

if TYPE_CHECKING:
    from src.config.scriptwriter_settings import ScriptWriterSettings


def get_story_script_prompt(
    settings: ScriptWriterSettings,
    article_summary: ArticleSummary,
    comments_summary: CommentsSummary,
) -> str:
    """Build the single-story script generation prompt.

    Args:
        settings: Application settings containing STORY_SCRIPT_* values.
        article_summary: The ArticleSummary domain object.
        comments_summary: The CommentsSummary domain object.

    Returns:
        A formatted prompt string ready to pass to the LLM.
    """
    min_turns = settings.STORY_SCRIPT_MIN_TURNS
    max_turns = settings.STORY_SCRIPT_MAX_TURNS
    min_words = settings.STORY_SCRIPT_MIN_WORDS
    max_words = settings.STORY_SCRIPT_MAX_WORDS

    # We serialize the dumps to pretty JSON for the prompt
    article_json = json.dumps(article_summary.model_dump(), indent=2)
    comments_json = json.dumps(comments_summary.model_dump(), indent=2)

    return (
        "You are a talented podcast scriptwriter. You will write a single "
        "segment for a tech podcast aimed at a curious, non-expert audience.\n"
        "Use the provided article summary and community comments to write a "
        "conversational, engaging dialogue.\n\n"
        "ARTICLE SUMMARY:\n"
        f"{article_json}\n\n"
        "COMMUNITY COMMENTS:\n"
        f"{comments_json}\n\n"
        "Your response MUST follow these constraints:\n"
        f"- dialogue: Between {min_turns} and {max_turns} turns total. "
        "A 'turn' is a single continuous speech block by one speaker.\n"
        f"- word count: The entire segment should be roughly {min_words} "
        f"to {max_words} words.\n"
        "- tone: Conversational, upbeat, and accessible. Avoid academic "
        "or dry jargon.\n"
        "- speaker: Use the name 'Speaker 1' for all dialogue "
        "(this is a single-host show).\n"
        "- The script should open by capturing the listener's attention "
        "(using the hook) and seamlessly blend the key points from the "
        "article with the notable perspectives from the comments."
    )


def get_roundup_script_prompt(
    settings: ScriptWriterSettings, story_scripts: list[PodcastScript]
) -> str:
    """Build the weekly roundup script generation prompt.

    Args:
        settings: Application settings containing ROUNDUP_SCRIPT_* values.
        story_scripts: A list of the complete PodcastScript domain objects.

    Returns:
        A formatted prompt string ready to pass to the LLM.
    """
    min_turns = settings.ROUNDUP_SCRIPT_MIN_TURNS
    max_turns = settings.ROUNDUP_SCRIPT_MAX_TURNS
    min_words = settings.ROUNDUP_SCRIPT_MIN_WORDS
    max_words = settings.ROUNDUP_SCRIPT_MAX_WORDS

    scripts_json = json.dumps(
        [script.model_dump() for script in story_scripts], indent=2
    )

    return (
        "You are a talented podcast scriptwriter. You will write a comprehensive "
        "weekly roundup segment for a tech podcast.\n"
        "You have been provided with the individual scripts for the top stories "
        "of the week. Summarize them into a cohesive, fast-paced sequence.\n\n"
        "STORY SCRIPTS:\n"
        f"{scripts_json}\n\n"
        "Your response MUST follow these constraints:\n"
        f"- dialogue: Between {min_turns} and {max_turns} turns total.\n"
        f"- word count: The entire roundup should be roughly {min_words} "
        f"to {max_words} words.\n"
        "- tone: Conversational, energetic, and engaging. Keep transitions crisp.\n"
        "- speaker: Use the name 'Speaker 1' for all dialogue.\n"
        "- Transition smoothly between stories. Do not just read the "
        "individual scripts back-to-back; synthesize them into a flowing "
        "weekly recap."
    )
