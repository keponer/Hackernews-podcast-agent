"""Quality Control and Pitch-Gating for TTS Synthesis."""

import logging
from pathlib import Path
from typing import Any

import numpy as np

from tts_server.config import settings
from tts_server.engine import Qwen3TTSEngine

logger = logging.getLogger("tts_server.quality_control")


def analyze_pitch(audio_data: Any, sr: int) -> float:
    """Calculates the median F0 (pitch) of an audio segment using librosa.yin.

    Args:
        audio_data: Float array of raw audio samples.
        sr: Sample rate in Hz.

    Returns:
        Median pitch frequency in Hz, or -1.0 if analysis fails or is skipped.
    """
    try:
        import librosa

        # Convert to float32 for librosa
        audio_f32 = np.array(audio_data, dtype=np.float32)
        # F0 range for human speech roughly 50Hz to 400Hz
        f0 = librosa.yin(audio_f32, fmin=50, fmax=400, sr=sr)
        # Remove NaNs
        f0_valid = f0[~np.isnan(f0)]
        if len(f0_valid) == 0:
            return -1.0
        return float(np.median(f0_valid))
    except ImportError:
        logger.warning("librosa not installed. Pitch analysis will be skipped.")
        return -1.0
    except Exception as e:
        logger.warning("Pitch analysis failed: %s", e)
        return -1.0


def compare_pitch(
    generated_f0: float, reference_f0: float, tolerance_hz: float
) -> bool:
    """Checks if the generated pitch is within the tolerance threshold.

    Args:
        generated_f0: Median pitch of the synthesized audio segment.
        reference_f0: Gold pitch reference frequency.
        tolerance_hz: Maximum permitted deviation in Hz.

    Returns:
        True if the pitch is within tolerance or if pitch calculations are invalid,
        otherwise False.
    """
    if generated_f0 < 0 or reference_f0 < 0:
        return True  # Bypass gating check if analysis failed or was disabled
    return abs(generated_f0 - reference_f0) <= tolerance_hz


def load_gold_f0(gold_path: str | None = None) -> float:
    """Loads a reference gold WAV file and returns its median F0 pitch.

    Args:
        gold_path: Path to the gold WAV reference.

    Returns:
        The reference median pitch in Hz, or -1.0 if not found or unreadable.
    """
    path_str = gold_path or settings.GOLD_REFERENCE_PATH
    path = Path(path_str)
    if not path.exists():
        logger.info("Gold reference not found at %s. Gating disabled.", path)
        return -1.0

    try:
        import soundfile as sf

        logger.info("Loading gold reference audio from %s...", path)
        gold_audio, gold_sr = sf.read(path)
        if len(gold_audio.shape) > 1:
            gold_audio = gold_audio.mean(axis=1)

        gold_f0 = analyze_pitch(gold_audio, gold_sr)
        if gold_f0 >= 0:
            logger.info("Gold reference F0 calculated: %.2f Hz", gold_f0)
        else:
            logger.warning("Failed to calculate pitch for gold reference.")
        return gold_f0
    except Exception as e:
        logger.warning("Error loading gold reference: %s", e)
        return -1.0


class GatedAudioSynthesizer:
    """Orchestrates generation of text segments with quality-gated retry logic.

    Validates generated audio segments on characters-per-second speed and
    pitch deviation from a gold standard reference.
    """

    def __init__(self, engine: Qwen3TTSEngine, gold_f0: float = -1.0) -> None:
        """Initialize with an engine and a reference pitch.

        Args:
            engine: Loaded Qwen3TTSEngine instance.
            gold_f0: Target gold reference frequency in Hz.
        """
        self.engine = engine
        self.gold_f0 = gold_f0

    def _evaluate_attempt(
        self,
        wavs: list[np.ndarray],
        sr: int,
        segment: str,
        speed_threshold: float,
        tolerance_hz: float,
    ) -> tuple[float, float, float, float, bool, bool]:
        """Calculates metrics for a single synthesis attempt.

        Returns:
            Tuple of (duration, speed, current_f0, pitch_diff, pitch_ok,
            current_is_correct).
        """
        duration = sum(len(w) for w in wavs) / sr if sr > 0 else 0
        speed = len(segment) / duration if duration > 0 else 0

        concat_wav = np.concatenate(wavs)
        current_f0 = analyze_pitch(concat_wav, sr)

        pitch_diff = float("inf")
        pitch_ok = False

        if self.gold_f0 >= 0 and current_f0 >= 0:
            pitch_diff = abs(current_f0 - self.gold_f0)
            pitch_ok = compare_pitch(current_f0, self.gold_f0, tolerance_hz)
        else:
            # Gating is disabled, or pitch analysis failed
            pitch_ok = True

        current_is_correct = speed >= speed_threshold and pitch_ok
        return duration, speed, current_f0, pitch_diff, pitch_ok, current_is_correct

    def _is_better_attempt(
        self,
        current_is_correct: bool,
        pitch_ok: bool,
        speed: float,
        pitch_diff: float,
        best_wavs_len: int,
        best_pitch_ok: bool,
        best_speed: float,
        best_pitch_diff: float,
    ) -> bool:
        """Determines if the current attempt is better than the best attempt
        seen so far.
        """
        if best_wavs_len == 0 or current_is_correct or (pitch_ok and not best_pitch_ok):
            return True
        if pitch_ok and best_pitch_ok:
            # Both pitch-ok: select the faster generation
            return speed > best_speed
        if not pitch_ok and not best_pitch_ok:
            # Both failed pitch: select the one closer to target pitch
            if pitch_diff < best_pitch_diff:
                return True
            if pitch_diff == best_pitch_diff:
                # Tie-breaker on pitch: select the faster generation
                return speed > best_speed
        return False

    def _log_final_outcome(
        self,
        segment_index: int,
        attempts: int,
        best_speed: float,
        speed_threshold: float,
        best_pitch_diff: float,
        tolerance_hz: float,
    ) -> None:
        """Logs warnings if selected generation failed speed/pitch gates."""
        if best_speed < speed_threshold and best_speed >= 0:
            logger.warning(
                "     Segment %d failed to reach optimal speed after %d attempts. "
                "Using best available.",
                segment_index + 1,
                attempts,
            )
        elif best_pitch_diff > tolerance_hz and best_pitch_diff != float("inf"):
            logger.warning(
                "     Segment %d passed speed but failed pitch (diff: %.2fHz) "
                "after %d attempts. Using best available.",
                segment_index + 1,
                best_pitch_diff,
                attempts,
            )

    def generate_segment_with_retry(
        self,
        segment: str,
        speaker: str,
        language: str | None = None,
        segment_index: int = 0,
        temperature: float | None = None,
        top_p: float | None = None,
    ) -> tuple[list[np.ndarray], int, float, float]:
        """Generates audio for a segment, retrying if speed or pitch is suboptimal.

        Runs generation up to settings.MAX_RETRIES times. Returns the first
        match meeting the criteria, or selects the best fallback.

        Args:
            segment: Plain text content to synthesize.
            speaker: Speaker identifier.
            language: Language code.
            segment_index: Index of the current segment for logging.
            temperature: Sampling temperature override.
            top_p: Top_p override.

        Returns:
            Tuple of (list of audio arrays, sample_rate, final_speed, final_duration).
        """
        best_wavs: list[np.ndarray] = []
        best_sr = self.engine.sample_rate
        best_speed = -1.0
        best_duration = 0.0
        best_pitch_diff = float("inf")
        best_pitch_ok = False

        logger.info(
            "Generating segment %d: %r",
            segment_index + 1,
            segment,
        )

        attempts = settings.MAX_RETRIES
        speed_threshold = settings.SPEED_THRESHOLD
        tolerance_hz = settings.PITCH_TOLERANCE_HZ

        try:
            import mlx.core as mx

            mx.random.seed(42)
        except ImportError:
            pass

        for attempt in range(attempts):
            wavs, sr = self.engine.generate_segment(
                segment,
                speaker,
                language=language,
                temperature=temperature,
                top_p=top_p,
            )

            if not wavs:
                continue

            duration, speed, current_f0, pitch_diff, pitch_ok, current_is_correct = (
                self._evaluate_attempt(wavs, sr, segment, speed_threshold, tolerance_hz)
            )

            f0_log = f"F0={current_f0:.2f}Hz" if current_f0 >= 0 else "F0=N/A"
            if current_f0 >= 0 and self.gold_f0 >= 0:
                f0_log += f" (diff: {pitch_diff:.2f}Hz)"

            logger.info(
                "     Attempt %d: Duration=%.2fs, Speed=%.2f chars/s, %s",
                attempt + 1,
                duration,
                speed,
                f0_log,
            )

            is_better = self._is_better_attempt(
                current_is_correct=current_is_correct,
                pitch_ok=pitch_ok,
                speed=speed,
                pitch_diff=pitch_diff,
                best_wavs_len=len(best_wavs),
                best_pitch_ok=best_pitch_ok,
                best_speed=best_speed,
                best_pitch_diff=best_pitch_diff,
            )

            if is_better:
                best_speed = speed
                best_wavs = wavs
                best_sr = sr
                best_duration = duration
                best_pitch_diff = pitch_diff
                best_pitch_ok = pitch_ok

            if current_is_correct:
                break

        self._log_final_outcome(
            segment_index,
            attempts,
            best_speed,
            speed_threshold,
            best_pitch_diff,
            tolerance_hz,
        )

        return best_wavs, best_sr, best_speed, best_duration
