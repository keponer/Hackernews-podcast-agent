#!/usr/bin/env python3
"""
Spike: Qwen3-TTS-12Hz-1.7B-CustomVoice Local HTTP Server (OpenAI Compatible) via MLX

This script demonstrates running Qwen3-TTS-CustomVoice behind an HTTP server
using the mlx-audio library. It mimics the standard OpenAI Text-to-Speech API
(`/v1/audio/speech`).

Supported speakers (built-in):
  Ryan, Aiden, Vivian, Serena, Uncle_Fu, Dylan, Eric, Ono_Anna, Sohee

Usage:
  pip install mlx-audio fastapi uvicorn requests openai soundfile numpy

  # Terminal 1 (Start Server):
  python scripts/spike_qwen3_tts_mlx.py serve

  # Terminal 2 (Test Client):
  python scripts/spike_qwen3_tts_mlx.py call
"""

import logging
import sys
import time
from pathlib import Path
from typing import Any

# ── Constants ──────────────────────────────────────────────────────────

MAX_NEW_TOKENS = 2048
DEFAULT_HOST = "0.0.0.0"
DEFAULT_PORT = 8000
DEFAULT_MODEL_PATH = "/Users/alejandro/Code/LLMs/Qwen_TTS_CustomVoice_MLX"
DEFAULT_SPEAKER = "Ryan"
DEFAULT_LANGUAGE = "en"
DEFAULT_INSTRUCTIONS = (
    "Voice Profile: A clear, natural, and entirely even-keeled voice.\n"
    "    Performance Instructions: Deliver the text with a steady, measured cadence \n"
    "    and an understated, matter-of-fact emotional baseline. Maintain a flat \n"
    "    tonal curve across sentence transitions. Do not react radically to "
    "punctuation\n"
    "    shifts, and avoid applying dramatic emphasis to individual words. Keep the \n"
    "    energy level completely consistent from the first word to the last."
)

DEFAULT_TEMPERATURE = 0.7  # Lower = more stable, less "creative"
DEFAULT_TOP_P = 0.9
DEFAULT_REPETITION_PENALTY = 1.05  # Prevents stuttering/looping
PAUSE_BETWEEN_SEGMENTS_SECONDS = 0.6  # Pause duration between generated phrases

GOLD_REFERENCE_PATH = "qwen3_tts_openai_output.wav"
PITCH_TOLERANCE_HZ = 10.0


# Speakers natively supported by the CustomVoice model
SUPPORTED_SPEAKERS = {
    "ryan",
    "aiden",
    "vivian",
    "serena",
    "uncle_fu",
    "dylan",
    "eric",
    "ono_anna",
    "sohee",
}

# ── Logging ────────────────────────────────────────────────────────────

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger("spike_qwen3_tts_mlx")


def analyze_pitch(audio_data: Any, sr: int) -> float:
    """Calculates median F0 of audio using librosa."""
    try:
        import librosa
        import numpy as np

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
        logger.warning(f"Pitch analysis failed: {e}")
        return -1.0


def compare_pitch(
    generated_f0: float, reference_f0: float, tolerance_hz: float
) -> bool:
    """Checks if generated pitch is within tolerance of reference pitch."""
    if generated_f0 < 0 or reference_f0 < 0:
        return True  # Pass if analysis failed (fallback)
    return abs(generated_f0 - reference_f0) <= tolerance_hz


def run_server(host: str, port: int, model_path: str) -> None:
    """Runs the Qwen3-TTS CustomVoice MLX server with an OpenAI-compatible API."""
    try:
        import io
        import os

        # Silence HuggingFace deadlocks warnings on multiprocessing
        os.environ["TOKENIZERS_PARALLELISM"] = "false"

        import numpy as np
        import soundfile as sf
        import uvicorn
        from fastapi import FastAPI, HTTPException, Response
        from mlx_audio.tts.utils import load_model
        from pydantic import BaseModel, Field
    except ImportError as e:
        logger.error(f"Missing dependency for server: {e}")
        logger.error(
            "Please install: pip install mlx-audio fastapi uvicorn pydantic soundfile"
        )
        sys.exit(1)

    app = FastAPI(title="Qwen3-TTS CustomVoice MLX local TTS API (OpenAI Compatible)")

    logger.info(f"Initializing Qwen3-TTS CustomVoice (MLX) from {model_path}...")
    start_load = time.time()

    model = load_model(model_path, strict=False)
    sample_rate = model.sample_rate

    logger.info(f"Model loaded in {time.time() - start_load:.2f}s (sr={sample_rate})")

    gold_f0 = -1.0
    try:
        if Path(GOLD_REFERENCE_PATH).exists():
            logger.info(f"Loading gold reference audio from {GOLD_REFERENCE_PATH}...")
            import soundfile as sf

            gold_audio, gold_sr = sf.read(GOLD_REFERENCE_PATH)
            if len(gold_audio.shape) > 1:
                gold_audio = gold_audio.mean(axis=1)
            gold_f0 = analyze_pitch(gold_audio, gold_sr)
            if gold_f0 >= 0:
                logger.info(f"Gold reference F0: {gold_f0:.2f} Hz")
            else:
                logger.warning("Failed to calculate pitch for gold reference.")
        else:
            logger.info(
                f"Gold reference not found at {GOLD_REFERENCE_PATH}. Gating disabled."
            )
    except Exception as e:
        logger.warning(f"Error loading gold reference: {e}")

    @app.get("/health")
    async def health_check() -> dict[str, Any]:
        return {
            "status": "ok",
            "model": model_path,
            "sample_rate": sample_rate,
            "supported_speakers": sorted(SUPPORTED_SPEAKERS),
        }

    def _chunk_text(text: str) -> list[str]:
        """Splits text into smaller chunks for better generation stability."""
        return [p.strip() for p in text.split("\n") if p.strip()]

    def _generate_audio_segment(
        segment: str,
        speaker: str,
        language: str,
        temperature: float = DEFAULT_TEMPERATURE,
        top_p: float = DEFAULT_TOP_P,
    ) -> tuple[list[np.ndarray], int]:
        """Generates audio for a single text segment using Qwen3-TTS via MLX.

        Args:
            segment: The text string to synthesize.
            speaker: Built-in speaker name (e.g. "Ryan", "Aiden").
            language: Target language (e.g. "English", "Chinese").

        Returns:
            Tuple of (list of numpy wav arrays, sample_rate).
        """
        kwargs: dict[str, Any] = {
            "text": segment,
            "lang_code": language,
            "voice": speaker,
            "max_tokens": MAX_NEW_TOKENS,
            "instruct": DEFAULT_INSTRUCTIONS,
            "temperature": temperature,
            "top_p": top_p,
            "repetition_penalty": DEFAULT_REPETITION_PENALTY,
            "top_k": 50,
            "verbose": False,
        }

        # The mlx_audio model.generate returns a generator yielding
        # GenerationResult objects
        wavs = []
        sr = sample_rate

        results = model.generate(**kwargs)
        for result in results:
            wavs.append(np.array(result.audio, dtype=np.float32))
            sr = result.sample_rate

        return wavs, sr

    def _generate_audio_segment_with_retry(
        segment: str,
        speaker: str,
        language: str,
        segment_index: int,
        temperature: float = DEFAULT_TEMPERATURE,
        top_p: float = DEFAULT_TOP_P,
    ) -> tuple[list[np.ndarray], int, float, float]:
        """Generates audio for a segment with retry logic based on speed and pitch."""
        import mlx.core as mx
        import numpy as np

        mx.random.seed(42)
        best_wavs: list[np.ndarray] = []
        best_sr = sample_rate
        best_speed = -1.0
        best_duration = 0.0
        best_pitch_diff = float("inf")
        best_pitch_ok = False
        attempts = 20

        speed_threshold = 13.0

        for attempt in range(attempts):
            wavs, sr = _generate_audio_segment(
                segment, speaker, language, temperature=temperature, top_p=top_p
            )

            if wavs:
                duration = sum(len(w) for w in wavs) / sr if sr > 0 else 0
                speed = len(segment) / duration if duration > 0 else 0

                import numpy as np

                concat_wav = np.concatenate(wavs)
                current_f0 = analyze_pitch(concat_wav, sr)

                pitch_diff = float("inf")
                pitch_ok = False

                if gold_f0 >= 0 and current_f0 >= 0:
                    pitch_diff = abs(current_f0 - gold_f0)
                    pitch_ok = compare_pitch(current_f0, gold_f0, PITCH_TOLERANCE_HZ)
                else:
                    # Gating disabled or pitch analysis failed
                    pitch_ok = True

                f0_log = ""
                if current_f0 >= 0:
                    f0_log = f"F0={current_f0:.2f}Hz"
                    if gold_f0 >= 0:
                        f0_log += f" (diff: {pitch_diff:.2f}Hz)"
                else:
                    f0_log = "F0=N/A"

                logger.info(
                    f"     Attempt {attempt + 1}: Duration={duration:.2f}s, "
                    f"Speed={speed:.2f} chars/s, {f0_log}"
                )

                current_is_correct = speed >= speed_threshold and pitch_ok

                is_better = False
                if (
                    len(best_wavs) == 0
                    or current_is_correct
                    or pitch_ok
                    and not best_pitch_ok
                ):
                    is_better = True
                elif pitch_ok and best_pitch_ok:
                    is_better = speed > best_speed
                elif not pitch_ok and not best_pitch_ok:
                    if pitch_diff < best_pitch_diff:
                        is_better = True
                    elif pitch_diff == best_pitch_diff:
                        is_better = speed > best_speed

                if is_better:
                    best_speed = speed
                    best_wavs = wavs
                    best_sr = sr
                    best_duration = duration
                    best_pitch_diff = pitch_diff
                    best_pitch_ok = pitch_ok

                if current_is_correct:
                    break

        if best_speed < speed_threshold and best_speed >= 0:
            logger.warning(
                f"     Segment {segment_index + 1} failed to reach optimal speed "
                f"after {attempts} attempts. Using best available."
            )
        elif best_pitch_diff > PITCH_TOLERANCE_HZ and best_pitch_diff != float("inf"):
            logger.warning(
                f"     Segment {segment_index + 1} passed speed but failed pitch "
                f"(diff: {best_pitch_diff:.2f}Hz) after {attempts} attempts. "
                "Using best available."
            )

        return best_wavs, best_sr, best_speed, best_duration

    # Standard OpenAI TTS Request Schema
    class OpenAITTSRequest(BaseModel):
        model: str = Field(default="tts-1")
        input: str
        voice: str = Field(default=DEFAULT_SPEAKER)
        response_format: str = Field(default="mp3")
        speed: float = Field(default=1.0)

    @app.post("/v1/audio/speech")
    async def generate_speech(request: OpenAITTSRequest) -> Response:
        logger.info(
            "Processing request for voice: %s | \n Input length: %d, \n input: %s",
            request.voice,
            len(request.input),
            request.input,
        )
        total_start = time.time()

        try:
            # Map OpenAI 'voice' field to a Qwen3 speaker name
            speaker = request.voice.capitalize()
            # Normalize casing for multi-word speakers
            speaker_lower = request.voice.lower().replace("-", "_")
            if speaker_lower not in SUPPORTED_SPEAKERS:
                logger.warning(
                    f"Unknown speaker '{request.voice}', "
                    f"falling back to '{DEFAULT_SPEAKER}'."
                )
                speaker = DEFAULT_SPEAKER
            else:
                # Use the canonical casing from config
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
                speaker = speaker_map.get(speaker_lower, DEFAULT_SPEAKER)

            import json

            try:
                script_data = json.loads(request.input)
                if isinstance(script_data, dict) and "dialogue" in script_data:
                    logger.info("Extracting text from properly formatted script.")
                    segments = []
                    for turn in script_data["dialogue"]:
                        text = turn.get("text", "").strip()
                        pause_ms = turn.get("pause_ms", 700)
                        if text:
                            segments.append({"text": text, "pause_ms": pause_ms})
                else:
                    logger.info("The script is not properly formatted.")
                    segments = [
                        {"text": seg, "pause_ms": 700}
                        for seg in _chunk_text(request.input)
                    ]
            except (json.JSONDecodeError, TypeError):
                segments = [
                    {"text": seg, "pause_ms": 700} for seg in _chunk_text(request.input)
                ]

            all_audio_data: list[np.ndarray] = []
            actual_sr = sample_rate

            logger.info(
                f"Divided input into {len(segments)} segments. "
                f"Generating audio with speaker: {speaker}..."
            )

            previous_pause_ms = 0
            for i, segment_data in enumerate(segments):
                segment_text = segment_data["text"]
                current_pause_ms = segment_data.get("pause_ms", 700)

                seg_start = time.time()
                logger.info(
                    f"  -> Generating segment {i + 1}/{len(segments)} "
                    f"({len(segment_text)} chars)... Segment: {segment_text}"
                )

                # Adding trailing dots creates a natural decay/silence
                wavs, sr, speed, seg_duration = _generate_audio_segment_with_retry(
                    segment_text, speaker, DEFAULT_LANGUAGE, segment_index=i
                )

                # Add a synthetic pause before appending the next segment
                if len(all_audio_data) > 0 and previous_pause_ms > 0:
                    silence = np.zeros(
                        int(actual_sr * (previous_pause_ms / 1000.0)),
                        dtype=np.float32,
                    )
                    all_audio_data.append(silence)

                if wavs:
                    all_audio_data.extend(wavs)
                actual_sr = sr
                previous_pause_ms = current_pause_ms
                logger.info(
                    "     Segment %d completed in %.2fs | audio_len=%.2fs | "
                    "words=%d | chars=%d | speed=%.2f chars/s",
                    i + 1,
                    time.time() - seg_start,
                    seg_duration,
                    len(segment_text.split()),
                    len(segment_text),
                    speed,
                )

            if all_audio_data:
                if previous_pause_ms > 0:
                    silence = np.zeros(
                        int(actual_sr * (previous_pause_ms / 1000.0)),
                        dtype=np.float32,
                    )
                    all_audio_data.append(silence)
                final_audio_data = np.concatenate(all_audio_data)
            else:
                final_audio_data = np.zeros(0, dtype=np.float32)

            # Save to buffer
            buffer = io.BytesIO()
            sf.write(buffer, final_audio_data, actual_sr, format="wav")
            buffer.seek(0)
            content = buffer.read()

            logger.info(
                "Total generation completed in %.2fs | segments=%d | audio_bytes=%d",
                time.time() - total_start,
                len(segments),
                len(content),
            )
            return Response(content=content, media_type="audio/wav")
        except Exception as e:
            logger.exception("TTS generation failed")
            raise HTTPException(status_code=500, detail=str(e)) from e

    uvicorn.run(app, host=host, port=port)


def block_client(base_url: str, voice: str, text: str, output_file: str) -> None:
    """Tests the server by sending an OpenAI-compatible request."""
    try:
        import httpx
        from openai import OpenAI
    except ImportError:
        logger.error("Missing 'openai'. Please pip install openai.")
        sys.exit(1)

    # Health check
    try:
        health_url = base_url.replace("/v1", "/health")
        logger.info(f"Checking server health at {health_url}...")
        with httpx.Client() as h_client:
            h_resp = h_client.get(health_url)
            h_resp.raise_for_status()
            logger.info(f"Server health OK: {h_resp.json()}")
    except Exception as e:
        logger.error(f"Server health check failed: {e}")
        logger.info("Make sure the server is running.")
        return

    logger.info(f"Sending OpenAI-compatible request to {base_url}/audio/speech...")

    # We point the standard OpenAI client at our local server
    client = OpenAI(
        base_url=base_url,
        api_key="not-needed",  # Local API doesn't need a real key
        http_client=httpx.Client(),
    )

    try:
        start_time = time.time()
        response = client.audio.speech.create(
            model="qwen3-tts-custom-voice",
            voice=voice,
            input=text,
        )

        response.stream_to_file(output_file)

        logger.info(
            "Success! Audio saved to %s in %.2fs",
            output_file,
            time.time() - start_time,
        )
    except Exception as e:
        logger.error(f"Error: {e}")
        logger.info("Make sure the server is running.")


def analyze_audio(audio_path: str, gold_path: str, tolerance: float) -> None:
    """Tests the generated audio pitch against the gold reference."""
    try:
        import soundfile as sf

        if not Path(audio_path).exists():
            logger.error(f"Audio file not found: {audio_path}")
            return

        if not Path(gold_path).exists():
            logger.error(f"Gold reference file not found: {gold_path}")
            return

        logger.info(f"Analyzing pitch for: {audio_path} against {gold_path}")

        audio, sr = sf.read(audio_path)
        if len(audio.shape) > 1:
            audio = audio.mean(axis=1)

        gold, gold_sr = sf.read(gold_path)
        if len(gold.shape) > 1:
            gold = gold.mean(axis=1)

        f0 = analyze_pitch(audio, sr)
        gold_f0 = analyze_pitch(gold, gold_sr)

        if f0 < 0 or gold_f0 < 0:
            logger.error("Failed to extract pitch from one or both audio files.")
            return

        logger.info(f"Generated Audio F0: {f0:.2f} Hz")
        logger.info(f"Gold Reference F0:  {gold_f0:.2f} Hz")

        diff = abs(f0 - gold_f0)
        passed = compare_pitch(f0, gold_f0, tolerance)

        logger.info(f"Difference:         {diff:.2f} Hz")
        logger.info(f"Tolerance limit:    {tolerance:.2f} Hz")
        logger.info(f"Result:             {'✅ PASS' if passed else '❌ FAIL'}")
    except Exception as e:
        logger.error(f"Error during analysis: {e}")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(
        description="Qwen3-TTS CustomVoice MLX local TTS API (OpenAI Compatible) spike."
    )
    subparsers = parser.add_subparsers(dest="mode", help="Mode: serve or call")

    # Serve subcommand
    serve_parser = subparsers.add_parser("serve", help="Start the TTS server")
    serve_parser.add_argument(
        "--host",
        type=str,
        default=DEFAULT_HOST,
        help=f"Host to bind (default: {DEFAULT_HOST})",
    )
    serve_parser.add_argument(
        "--port",
        type=int,
        default=DEFAULT_PORT,
        help=f"Port to bind (default: {DEFAULT_PORT})",
    )
    serve_parser.add_argument(
        "--model-path",
        type=str,
        default=DEFAULT_MODEL_PATH,
        help=f"Path to Qwen3-TTS model (default: {DEFAULT_MODEL_PATH})",
    )

    # Call subcommand
    call_parser = subparsers.add_parser(
        "call", help="Test the TTS server with a client request"
    )
    call_parser.add_argument(
        "--url",
        type=str,
        default=f"http://localhost:{DEFAULT_PORT}/v1",
        help=f"Server base URL (default: http://localhost:{DEFAULT_PORT}/v1)",
    )
    call_parser.add_argument(
        "--voice",
        type=str,
        default=DEFAULT_SPEAKER,
        help=(
            f"Speaker voice (default: {DEFAULT_SPEAKER}). "
            f"Options: {', '.join(sorted(SUPPORTED_SPEAKERS))}"
        ),
    )
    call_parser.add_argument(
        "--text",
        type=str,
        default="Welcome to the HackerNews weekly podcast.",
        help="Text to synthesize",
    )
    call_parser.add_argument(
        "--output",
        type=str,
        default="qwen3_tts_mlx_openai_output.wav",
        help="Output filename (default: qwen3_tts_mlx_openai_output.wav)",
    )

    # Analyze subcommand
    analyze_parser = subparsers.add_parser(
        "analyze", help="Analyze and compare pitch between two audio files"
    )
    analyze_parser.add_argument(
        "--audio",
        type=str,
        required=True,
        help="Path to generated audio file to analyze",
    )
    analyze_parser.add_argument(
        "--gold",
        type=str,
        default=GOLD_REFERENCE_PATH,
        help=f"Path to gold reference audio file (default: {GOLD_REFERENCE_PATH})",
    )
    analyze_parser.add_argument(
        "--tolerance",
        type=float,
        default=PITCH_TOLERANCE_HZ,
        help=f"Tolerance in Hz for PASS/FAIL (default: {PITCH_TOLERANCE_HZ})",
    )

    # Help subcommand
    subparsers.add_parser("help", help="Show this help message and exit")

    args = parser.parse_args()

    if args.mode == "serve":
        run_server(args.host, args.port, args.model_path)
    elif args.mode == "call":
        block_client(args.url, args.voice, args.text, args.output)
    elif args.mode == "analyze":
        analyze_audio(args.audio, args.gold, args.tolerance)
    elif args.mode == "help":
        parser.print_help()
        print("\n--- 'serve' command arguments ---")
        serve_parser.print_help()
        print("\n--- 'call' command arguments ---")
        call_parser.print_help()
        print("\n--- 'analyze' command arguments ---")
        analyze_parser.print_help()
        sys.exit(0)
    else:
        parser.print_help()
        print("\n--- 'serve' command arguments ---")
        serve_parser.print_help()
        print("\n--- 'call' command arguments ---")
        call_parser.print_help()
        print("\n--- 'analyze' command arguments ---")
        analyze_parser.print_help()
        sys.exit(1)
