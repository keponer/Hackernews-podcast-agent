"""MLX-based Qwen3-TTS Inference Engine."""

import logging
from typing import Any, List, Tuple
import numpy as np

from tts_server.config import settings

logger = logging.getLogger("tts_server.engine")

# Lazy/conditional imports to prevent import errors on non-Apple-Silicon / non-MLX machines
try:
    import mlx.core as mx
    from mlx_audio.tts.utils import load_model

    MLX_AVAILABLE = True
except ImportError:
    MLX_AVAILABLE = False
    mx = None
    load_model = None


class Qwen3TTSEngine:
    """Wrapper around the Qwen3-TTS MLX model for loading and synthesis."""

    def __init__(self, model_path: str = None) -> None:
        self.model_path = model_path or settings.MODEL_PATH
        self.model = None
        self.sample_rate = 24000  # Default fallback sample rate

    def load(self) -> None:
        """Lazily load the MLX model and set sample rate."""
        if self.model is not None:
            return

        if not MLX_AVAILABLE:
            raise RuntimeError(
                "mlx-audio and mlx are not installed. "
                "Qwen3TTSEngine cannot load the model on this machine."
            )

        logger.info("Loading Qwen3-TTS model from %s...", self.model_path)
        self.model = load_model(self.model_path, strict=False)
        self.sample_rate = self.model.sample_rate
        logger.info("Model loaded successfully. Sample rate: %d Hz", self.sample_rate)

    def get_canonical_speaker(self, voice: str) -> str:
        """Map standard/arbitrary voice names to canonical Qwen3-TTS speaker names.

        Args:
            voice: The voice identifier.

        Returns:
            A string with the canonical speaker name.
        """
        voice_lower = voice.lower().replace("-", "_")
        if voice_lower not in settings.SUPPORTED_SPEAKERS:
            logger.warning(
                "Unknown speaker '%s', falling back to default '%s'.",
                voice,
                settings.DEFAULT_SPEAKER,
            )
            return settings.DEFAULT_SPEAKER

        speaker_map = {
            "ryan": "Ryan",
            "aiden": "Aiden",
            "vivian": "Vivian",
            "serena": "Serena",
            "uncle_fu": "Uncle_Fu",
            "dylan": "Dylan",
            "eric": "Eric",
            "ono_anna": "Ono_Anna",
            "sohee": "Sohee",
        }
        return speaker_map.get(voice_lower, settings.DEFAULT_SPEAKER)

    def generate_segment(
        self,
        text: str,
        voice: str,
        language: str = None,
        temperature: float = None,
        top_p: float = None,
    ) -> Tuple[List[np.ndarray], int]:
        """Synthesize raw audio segments for a single text chunk.

        Args:
            text: The text to convert to speech.
            voice: The voice character to use.
            language: The target language code.
            temperature: Sampling temperature.
            top_p: Nucleus sampling parameter.

        Returns:
            Tuple of (list of numpy arrays, sample_rate).
        """
        self.load()

        canonical_voice = self.get_canonical_speaker(voice)
        lang = language or settings.DEFAULT_LANGUAGE
        temp = temperature if temperature is not None else settings.DEFAULT_TEMPERATURE
        tp = top_p if top_p is not None else settings.DEFAULT_TOP_P

        logger.info(
            "Generating audio segment using voice '%s' (input length: %d)",
            canonical_voice,
            len(text),
        )

        # Set random seed for MLX reproducible generation if mlx is available
        if MLX_AVAILABLE and mx is not None:
            mx.random.seed(42)

        kwargs = {
            "text": text,
            "lang_code": lang,
            "voice": canonical_voice,
            "max_tokens": settings.MAX_NEW_TOKENS,
            "instruct": settings.DEFAULT_INSTRUCTIONS,
            "temperature": temp,
            "top_p": tp,
            "repetition_penalty": settings.DEFAULT_REPETITION_PENALTY,
            "top_k": 50,
            "verbose": False,
        }

        wavs = []
        sr = self.sample_rate

        results = self.model.generate(**kwargs)
        for result in results:
            # result.audio is expected to be a numpy-like or float array of audio samples
            wavs.append(np.array(result.audio, dtype=np.float32))
            sr = result.sample_rate

        return wavs, sr
