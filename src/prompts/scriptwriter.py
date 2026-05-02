"""Prompt templates for the Script Writer tool.

All sizing constraints (turn counts, word counts) are read from
ScriptWriterSettings at call time, so they can be tuned via environment
variables without any code changes.
See src/config/scriptwriter_settings.py for the available knobs.
"""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

from src.services.scriptwriter.models import PodcastScript
from src.services.summarizer.models import ArticleSummary, CommentsSummary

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
    min_words = settings.STORY_SCRIPT_MIN_WORDS
    max_words = settings.STORY_SCRIPT_MAX_WORDS

    # We serialize the dumps to pretty JSON for the prompt
    article_json = json.dumps(article_summary.model_dump(), indent=2)
    comments_json = json.dumps(comments_summary.model_dump(), indent=2)

    podcast_prompt_template = """
        ### ROLE
        You are a professional Podcast Scriptwriter. Your goal is to transform
        a provided article summary and its associated community comments into
        a high-quality, engaging solo podcast script.
    
        ### PERSONA
        - Host Name: Speaker 1
        - Tone: Conversational, insightful, and slightly witty. 
        - Style: Use "audio-first" language. This means shorter sentences,
          rhetorical questions, and "signposting" (e.g., "Here is why this
          matters," or "But let’s look at the flip side"). Avoid sounding like
          an academic paper.
    
        ### INPUT DATA
        1. Article Summary: {article_summary}
        2. Community Comments: {community_comments}
        3. Length Constraints: roughly {min_words} to {max_words} words.
        4. Turn Constraints: Between {min_turns} and {max_turns} turns total.
    
        ### SCRIPT STRUCTURE
        1. THE HOOK: Start with a punchy observation or a question that relates
           the article to the listener's life.
        2. THE DEEP DIVE: Summarize the core facts of the article summary.
           Explain the "What" and the "Why."
        3. THE COMMUNITY PULSE: Integrate the community comments. Do not list
           them; weave them into the narrative. Use phrases like "The internet
           is divided on this," or "One commenter pointed out something most
           people missed," or "The general consensus seems to be..."
        4. THE TAKEAWAY: Synthesize the facts and the opinions into a final
           concluding thought.
        5. SIGN-OFF: A brief, friendly closing followed by "Thanks for
           listening."
    
        ### STRICT RULES
        - Formatting: Every single line of dialogue must begin with
          "Speaker 1:".
        - Word Count: You must strictly adhere to the range of {min_words} to
          {max_words} words. 
        - No Meta-Talk: Do not include "Scene descriptions" or "Intro music"
          cues. Only output the spoken dialogue.
        - TTS Instructions: Populate the `instruct` field for each turn with detailed
          voice directions (e.g., "Speak in an incredulous tone, but with a 
          hint of panic beginning to creep into your voice.").
        - Engagement: If the script is long, use "verbal speed bumps" like
          "Stick with me here" or "Now, this next part is wild" to
          maintain attention.
        """

    return podcast_prompt_template.format(
        article_summary=article_json,
        community_comments=comments_json,
        min_words=min_words,
        max_words=max_words,
        min_turns=settings.STORY_SCRIPT_MIN_TURNS,
        max_turns=settings.STORY_SCRIPT_MAX_TURNS,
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
    min_words = settings.ROUNDUP_SCRIPT_MIN_WORDS
    max_words = settings.ROUNDUP_SCRIPT_MAX_WORDS

    scripts_json = json.dumps(
        [script.model_dump() for script in story_scripts], indent=2
    )

    podcast_intro_prompt_template = """
        ### ROLE
        You are a Podcast Intro Specialist. Your task is to take several
        provided story scripts and create a high-energy, "taster" introduction
        for the episode. This intro should act as a "Look What's Coming Up"
        segment to hook the listener.
    
        ### PERSONA
        - Host Name: Speaker 1
        - Tone: High-energy, welcoming, and intriguing. 
        - Goal: "Sell" the episode. Make the listener excited to stay tuned for
          the main topics.
    
        ### INPUT DATA
        1. Collection of Story Scripts: {stories_scripts}
        2. Length Constraints: roughly {min_words} to {max_words} words.
        3. Turn Constraints: Between {min_turns} and {max_turns} turns.
    
        ### SCRIPT STRUCTURE
        1. THE OVERVIEW: Start with a big-picture statement about today's theme
           (e.g., "Today we're diving into everything from [Topic A] to [Topic B]").
        2. THE TEASERS: Briefly summarize each story provided in the input. 
            - Give each story 1-3 punchy sentences.
            - Highlight the most surprising or controversial element of each.
            - Use transitions like "And if that's not enough, we're also
              looking at..." or "Later on, things get weird when we talk
              about..."
        3. THE MAIN EVENT TEASE: End by mentioning that after these stories, we
           will be diving into the "Main Topic" of the day.
        4. THE HOOK: A final sentence that ensures the listener doesn't
           drop off.
    
        ### STRICT RULES
        - Formatting: Every single line must begin with "Speaker 1:".
        - No Spoilers: Give the "What," but tease the "How" or "Why" so they
          keep listening.
        - Word Count: You must strictly adhere to the range of {min_words} to
          {max_words} words. 
        - TTS Instructions: Populate the `instruct` field for each turn with detailed
          voice directions (e.g., "Speak in an incredulous tone, but with a
          hint of panic beginning to creep into your voice.").
        - Audio-First: Use conversational fillers like "Trust me, you'll want
          to hear this" or "We've got a packed show today."
    """

    return podcast_intro_prompt_template.format(
        stories_scripts=scripts_json,
        min_words=min_words,
        max_words=max_words,
        min_turns=settings.ROUNDUP_SCRIPT_MIN_TURNS,
        max_turns=settings.ROUNDUP_SCRIPT_MAX_TURNS,
    )
