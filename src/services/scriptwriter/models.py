"""Domain models for the Script Writer tool."""

from pydantic import BaseModel, Field, field_validator


class DialogueTurn(BaseModel):
    """A single turn of dialog in a podcast script."""

    speaker: str = Field(description="The name of the speaker (e.g., 'Speaker 1').")
    text: str = Field(description="The exact words the speaker should say.")
    pause_ms: int | None = Field(
        default=700,
        description="Pause in milliseconds after this turn to the next one.",
    )

    @field_validator("pause_ms")
    @classmethod
    def cap_pause_ms(cls, v: int | None) -> int | None:
        """Ensure pause_ms does not exceed 2000ms."""
        if v is None:
            return None
        if v > 2000 or v <= 200:
            return 700
        return v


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
