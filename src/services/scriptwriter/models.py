"""Domain models for the Script Writer tool."""

from pydantic import BaseModel, Field


class DialogueTurn(BaseModel):
    """A single turn of dialog in a podcast script."""

    speaker: str = Field(description="The name of the speaker (e.g., 'Speaker 1').")
    text: str = Field(description="The exact words the speaker should say.")
    instruct: str | None = Field(
        default=None,
        description=(
            "Instructions for the TTS voice "
            "(e.g., 'Speak happily', 'Tone of surprise')."
        ),
    )


class PodcastScript(BaseModel):
    """A conversational podcast script for a single story."""

    story_id: int = Field(description="HN item ID of the story this script covers.")
    title: str = Field(description="The title of the story being discussed.")
    dialogue: list[DialogueTurn] = Field(
        description="The chronological list of dialogue turns making up the segment."
    )


class RoundupScript(BaseModel):
    """A conversational podcast script summarizing multiple stories."""

    dialogue: list[DialogueTurn] = Field(
        description="The chronological list of dialogue turns for the weekly roundup."
    )
