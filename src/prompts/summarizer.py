"""Prompt templates for the Summarizer tool.

All sizing constraints (word counts, list lengths) are read from
SummarizerSettings at call time, so they can be tuned via environment
variables without any code changes.
See src/config/summarizer_settings.py for the available knobs.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from src.config.summarizer_settings import SummarizerSettings


def get_article_summary_prompt(  # noqa: E501
    settings: SummarizerSettings, title: str, text: str
) -> str:
    """Build the article summarization prompt with settings-based constraints.

    Args:
        settings: Application settings containing SUMMARY_ARTICLE_* values.
        title: The article's title.
        text: The full article text to summarize.

    Returns:
        A formatted prompt string ready to pass to the LLM.
    """
    min_kp = settings.SUMMARY_ARTICLE_MIN_KEY_POINTS
    max_kp = settings.SUMMARY_ARTICLE_MAX_KEY_POINTS
    min_w = settings.SUMMARY_ARTICLE_MIN_WORDS
    max_w = settings.SUMMARY_ARTICLE_MAX_WORDS

    return (
        "You are a podcast producer preparing material for a tech podcast "
        "aimed at a curious, non-expert audience.\n"
        "Summarize the following article so that a podcast host can present "
        "it engagingly in a few minutes.\n\n"
        f"ARTICLE TITLE: {title}\n\n"
        f"ARTICLE TEXT:\n{text}\n\n"
        "Your response MUST follow these constraints:\n"
        "- hook: Exactly 1–2 sentences explaining why this story matters. "
        "This is the opening line the host will read verbatim.\n"
        f"- key_points: Between {min_kp} and {max_kp} bullet points. "
        "Each point should be 20–30 words, covering a distinct main idea.\n"
        f"- summary: A narrative summary between {min_w} and {max_w} words. "
        "Written in conversational language suitable for reading aloud — "
        "not academic or formal.\n\n"
        "Always use plain language. Avoid jargon unless central to the story. "
        "Do not editorialize beyond what the article says."
    )


def get_comments_summary_prompt(
    settings: SummarizerSettings, story_id: int, comments_text: str
) -> str:
    """Build the comment-thread summarization prompt with settings-based constraints.

    Args:
        settings: Application settings containing SUMMARY_COMMENTS_* values.
        story_id: The HN story ID (included in the prompt for context).
        comments_text: The raw comment text to distill.

    Returns:
        A formatted prompt string ready to pass to the LLM.
    """
    min_i = settings.SUMMARY_COMMENTS_MIN_INSIGHTS
    max_i = settings.SUMMARY_COMMENTS_MAX_INSIGHTS
    min_p = settings.SUMMARY_COMMENTS_MIN_PERSPECTIVES
    max_p = settings.SUMMARY_COMMENTS_MAX_PERSPECTIVES
    min_w = settings.SUMMARY_COMMENTS_MIN_WORDS
    max_w = settings.SUMMARY_COMMENTS_MAX_WORDS

    return (
        "You are a podcast producer preparing material for a tech podcast.\n"
        "Distill the most valuable insights from this Hacker News comment "
        f"thread (story ID: {story_id}).\n\n"
        f"COMMENTS:\n{comments_text}\n\n"
        "Your response MUST follow these constraints:\n"
        f"- key_insights: Between {min_i} and {max_i} insights. "
        "Each should be 20–30 words capturing an informative or expert "
        "observation from the community.\n"
        f"- notable_perspectives: Between {min_p} and {max_p} contrarian or "
        "expert viewpoints that add interesting tension or depth.\n"
        f"- summary: A narrative synthesis between {min_w} and {max_w} words, "
        "suitable for reading aloud. Focus on substance and disagreements.\n"
        "- total_comments_analyzed: The number of comments you processed.\n\n"
        "Skip low-signal comments (+1, jokes, off-topic, very short replies). "
        "Prioritize technical depth, expert experience, and constructive "
        "disagreement."
    )
