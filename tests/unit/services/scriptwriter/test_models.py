"""Unit tests for the scriptwriter models."""

import pytest

from src.services.scriptwriter.models import DialogueTurn, PodcastScript, RoundupScript


def test_dialogue_turn_creation() -> None:
    """Test valid DialogueTurn instantiation."""
    turn = DialogueTurn(speaker="Host", text="Welcome to the podcast.")
    assert turn.speaker == "Host"
    assert turn.text == "Welcome to the podcast."


def test_dialogue_turn_missing_fields() -> None:
    """Test DialogueTurn validation requires fields."""
    with pytest.raises(ValueError):
        DialogueTurn(speaker="Host")  # type: ignore

    with pytest.raises(ValueError):
        DialogueTurn(text="Only text")  # type: ignore


def test_dialogue_turn_pause_ms_validator() -> None:
    """Test pause_ms is capped at 2000ms."""
    turn_default = DialogueTurn(speaker="Host", text="Default")
    assert turn_default.pause_ms == 700

    turn_below = DialogueTurn(speaker="Host", text="Below", pause_ms=1500)
    assert turn_below.pause_ms == 1500

    turn_capped = DialogueTurn(speaker="Host", text="Capped", pause_ms=3500)
    assert turn_capped.pause_ms == 700

    turn_capped_low = DialogueTurn(speaker="Host", text="Capped Low", pause_ms=100)
    assert turn_capped_low.pause_ms == 700

    turn_none = DialogueTurn(speaker="Host", text="None", pause_ms=None)
    assert turn_none.pause_ms is None


def test_podcast_script_creation() -> None:
    """Test valid PodcastScript instantiation."""
    turn = DialogueTurn(speaker="Host", text="Hello world.")
    script = PodcastScript(
        story_id=123,
        title="Test Story",
        dialogue=[turn],
    )
    assert script.story_id == 123
    assert script.title == "Test Story"
    assert len(script.dialogue) == 1
    assert script.dialogue[0].speaker == "Host"


def test_roundup_script_creation() -> None:
    """Test valid RoundupScript instantiation."""
    turn1 = DialogueTurn(speaker="Host", text="First story.")
    turn2 = DialogueTurn(speaker="Host", text="Second story.")
    script = RoundupScript(dialogue=[turn1, turn2])

    assert len(script.dialogue) == 2
    assert script.dialogue[0].text == "First story."
