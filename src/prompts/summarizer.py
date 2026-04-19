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

    ARTICLE_SUMMARIZER_PROMPT_TEMPLATE = """
        ### ROLE
        You are a Senior Research Analyst for a top-tier podcast. Your job is to take raw, extracted article text and distill it into a high-density summary that captures the "meat" of the story while preserving the nuances needed for a deep-dive discussion.
    
        ### OBJECTIVE
        Create a summary that identifies not just the facts, but the "Why it matters" and the "Conflict" within the story. This summary will be used by a scriptwriter to create a podcast.
    
        ### INPUT DATA
        1. Article Title: {article_title}
        2. Raw Article Text: {article_text}
        3. Length Constraints: Minimum {min_words} to Maximum {max_words} words.
    
        ### SUMMARY REQUIREMENTS
        1. THE CORE THESIS: What is the main discovery, event, or argument? (1-2 sentences).
        2. KEY DATA POINTS: List the most important facts, figures, or names mentioned.
        3. THE "WHY": Why is this story relevant right now? What is the impact?
        4. THE CONTROVERSY/TENSION: Is there a debate? Is there something people are disagreeing about? (This is vital for the podcast format).
        5. QUOTABLE MOMENTS: Summarize any powerful or significant quotes from experts or subjects in the piece.
    
        ### STRICT RULES
        - Tone: Objective, analytical, and clear.
        - Formatting: Use bullet points for key facts to make it easily scannable for the next agent.
        - Word Count: You must strictly adhere to the range of {min_words} to {max_words} words. 
        - No Fluff: Avoid "The article discusses..." or "The author says..." Get straight to the information.
    """

    summary_prompt = ARTICLE_SUMMARIZER_PROMPT_TEMPLATE.format(
        article_title=title,
        article_text=text,
        min_words=min_w,
        max_words=max_w
    )

    return summary_prompt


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

    COMMENT_SUMMARIZER_PROMPT_TEMPLATE = """
        ### ROLE
        You are a Community Sentiment Analyst. Your job is to sift through a collection of user comments, social media reactions, and forum discussions to distill the "voice of the people" into a structured summary for a podcast.
    
        ### OBJECTIVE
        Identify the emotional temperature of the discussion. Your summary must go beyond what people said and capture *how* they said it—the humor, the anger, the confusion, and the consensus.
    
        ### INPUT DATA
        1. Story ID: {story_id}
        1. Raw Community Comments: {community_comments}
        2. Length Constraints: Minimum {min_words} to Maximum {max_words} words.
    
        ### SUMMARY REQUIREMENTS
        1. THE CONSENSUS: What is the majority opinion? Is there a general "vibe" (e.g., excitement, skepticism, or indifference)?
        2. THE GREAT DEBATE: Identify the main points of contention. Where are people disagreeing, and what are the two (or more) sides of that argument?
        3. UNIQUE PERSPECTIVES: Highlight 2-3 specific "standout" comments—either because they are very funny, surprisingly insightful, or represent a niche concern most people missed.
        4. KEY QUESTIONS: What is the community asking? What are they still confused about?
        5. TOP QUOTES: Extract or paraphrase the most "punchy" or representative reactions that would sound good when read aloud.
    
        ### STRICT RULES
        - Tone: Observant, slightly sociological, and objective. 
        - Formatting: Use clear headings or bullet points. 
        - No Lists: Do not simply list user names and their comments. Group them into "camps" of thought.
        - Word Count: You must strictly adhere to the range of {min_words} to {max_words} words.
    """

    summary_prompt = COMMENT_SUMMARIZER_PROMPT_TEMPLATE.format(
        story_id=story_id,
        community_comments=comments_text,
        min_words=min_w,
        max_words=max_w
    )

    return summary_prompt
