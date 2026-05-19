"""Helper utilities for text processing and audio manipulation."""

import json
import logging
from typing import Any, Dict, List
import numpy as np

logger = logging.getLogger("tts_server.utils")


def chunk_text(text: str) -> List[str]:
    """Splits plain text into smaller paragraphs/chunks based on newlines.

    Args:
        text: The raw input text.

    Returns:
        List of non-empty text chunks.
    """
    return [p.strip() for p in text.split("\n") if p.strip()]


def parse_input_text(input_data: str) -> List[Dict[str, Any]]:
    """Parses input speech request text.

    If the input is a valid JSON document containing a "dialogue" structure,
    it parses each dialogue turn and its corresponding pause duration.
    Otherwise, it treats the input as plain text and splits it by newlines.

    Args:
        input_data: The text input from the API request.

    Returns:
        A list of dictionaries with "text" and "pause_ms" keys.
    """
    try:
        data = json.loads(input_data)
        if isinstance(data, dict) and "dialogue" in data:
            logger.info("Successfully parsed input as JSON dialogue script.")
            segments = []
            for turn in data["dialogue"]:
                text = turn.get("text", "").strip()
                pause_ms = turn.get("pause_ms", 700)
                if text:
                    segments.append({"text": text, "pause_ms": pause_ms})
            return segments
    except (json.JSONDecodeError, TypeError):
        pass

    logger.info("Input not in JSON dialogue format. Parsing as plain text chunks.")
    return [{"text": chunk, "pause_ms": 700} for chunk in chunk_text(input_data)]


def create_silence(duration_ms: float, sample_rate: int) -> np.ndarray:
    """Generates a silence buffer (flat array of zeros) for the given duration.

    Args:
        duration_ms: Duration of the pause in milliseconds.
        sample_rate: Audio sampling rate (Hz).

    Returns:
        A numpy array containing zeros.
    """
    if duration_ms <= 0 or sample_rate <= 0:
        return np.zeros(0, dtype=np.float32)
    return np.zeros(int(sample_rate * (duration_ms / 1000.0)), dtype=np.float32)


def concatenate_audio(audio_segments: List[np.ndarray]) -> np.ndarray:
    """Safely concatenates multiple audio segment arrays.

    Args:
        audio_segments: List of numpy arrays containing audio waveforms.

    Returns:
        A single concatenated numpy array.
    """
    if not audio_segments:
        return np.zeros(0, dtype=np.float32)
    return np.concatenate(audio_segments)
