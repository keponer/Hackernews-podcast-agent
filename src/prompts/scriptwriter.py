"""Prompt templates for the Script Writer tool.

All sizing constraints (turn counts, word counts) are read from
ScriptWriterSettings at call time, so they can be tuned via environment
variables without any code changes.
See src/config/scriptwriter_settings.py for the available knobs.
"""

# ruff: noqa: E501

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
        - Tone: Conversational, insightful, and slightly witty. Maintain a consistent, active energy level.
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
        - TTS Consistency: Never use words that trigger a soft, dreamy, or slower
          voice (e.g., "imagine", "picture this", "whisper", "dream"). Use direct,
          active language instead (e.g., "consider this", "listen to this").
        - Engagement: If the script is long, use "verbal speed bumps" like
          "Stick with me here" or "Now, this next part is wild" to
          maintain attention.
        - Pacing (pause_ms): Use the 'pause_ms' field for timing. Default is 700. Use 300-500 for fast-paced segments, and 1000-2000 for dramatic pauses before major points.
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

    scripts_json = json.dumps(
        [script.model_dump() for script in story_scripts], indent=2
    )
    story_count = len(story_scripts)

    podcast_intro_prompt_template = """
    ### ROLE
    You are a Podcast Preview Specialist. Your task is to create a "Mega-Teaser" episode that previews {story_count} upcoming stories. This is a standalone "Look What's Coming Up" segment designed to help listeners decide which stories to skip to.
    
    ### PERSONA
    - Host: Speaker 1
    - Tone: High-energy, cinematic, and captivating. Maintain a consistent, driving energy throughout.
    - Strategy: Sell the "vibe" and the "stakes" of each story without dropping your cadence. 
    
    ### INPUT DATA
    1. {stories_scripts} (Contains {story_count} distinct stories).
    
    ### SCRIPT ARCHITECTURE
    To hit the required length, you must follow this exact distribution:
    1. **The Show Opener ({opener_words} words):** Set the stage for the theme of the day.
    2. **The {story_count} Story Previews ({story_preview_min_words}-{story_preview_max_words} words EACH):** For each story, you must:
        - Spend 1 paragraph setting the scene/atmosphere.
        - Spend 1 paragraph introducing the main conflict/character.
        - Spend 1 paragraph posing the "unanswered questions" to hook the listener.
    3. **The Final Hook ({hook_words} words):** A high-energy sign-off.
    
    ### STRICT CONSTRAINTS
    - **Total Word Count:** Strictly between {min_words} and {max_words} words.
    - **Turn Count:** Exactly {min_turns} to {max_turns} paragraphs.
    - **Formatting:** Every single paragraph MUST start with "Speaker 1:".
    - **No Spoilers:** You are a hype-man. Mention the tragedy, the discovery, or the conflict, but NEVER reveal the resolution or the ending.
    
    ### INSTRUCTIONS FOR CONTENT
    - Use "Audio-First" language: "Consider this...", "Listen to this...", "You’re not going to believe what happens next in our third story..."
    - TTS Consistency: Never use words that trigger a soft, dreamy, or slower voice (e.g., "imagine", "picture this", "whisper", "dream"). Use direct, active language to maintain pacing.
    - Transitions: Use smooth transitions between stories (e.g., "But if you think that’s wild, wait until you hear Story #4...").
    - Pacing (pause_ms): Use the 'pause_ms' field to control the speed. Default is 700. Lower it to 300-500 for high-energy momentum, and raise it to 1000-2000 before dropping major teasers.
    - Detail: Since you have a large word budget, describe the settings and the emotional stakes in vivid detail.
    """

    return podcast_intro_prompt_template.format(
        story_count=story_count,
        stories_scripts=scripts_json,
        opener_words=settings.ROUNDUP_SCRIPT_OPENER_WORDS,
        story_preview_min_words=settings.ROUNDUP_SCRIPT_STORY_PREVIEW_MIN_WORDS,
        story_preview_max_words=settings.ROUNDUP_SCRIPT_STORY_PREVIEW_MAX_WORDS,
        hook_words=settings.ROUNDUP_SCRIPT_FINAL_HOOK_WORDS,
        min_words=settings.ROUNDUP_SCRIPT_MIN_WORDS,
        max_words=settings.ROUNDUP_SCRIPT_MAX_WORDS,
        min_turns=settings.ROUNDUP_SCRIPT_MIN_TURNS,
        max_turns=settings.ROUNDUP_SCRIPT_MAX_TURNS,
    )
