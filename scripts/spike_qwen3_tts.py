#!/usr/bin/env python3
"""
Spike: Qwen3-TTS-12Hz-1.7B-CustomVoice Local HTTP Server (OpenAI Compatible)

This script demonstrates running Qwen3-TTS-CustomVoice behind an HTTP server
that mimics the standard OpenAI Text-to-Speech API (`/v1/audio/speech`).

By building or using an OpenAI-compatible endpoint, our agent code can
use standard libraries (like the `openai` Python package) and we can easily swap
this spike out later for a dedicated server tool like LocalAI or openedai-speech.

Supported speakers (built-in):
  Ryan, Aiden, Vivian, Serena, Uncle_Fu, Dylan, Eric, Ono_Anna, Sohee

Usage:
  pip install qwen-tts torch soundfile fastapi uvicorn requests openai

  # Terminal 1 (Start Server):
  python scripts/spike_qwen3_tts.py serve

  # Terminal 2 (Test Client):
  python scripts/spike_qwen3_tts.py call
"""

import logging
import sys
import time
from typing import Any

# ── Constants ──────────────────────────────────────────────────────────

MAX_NEW_TOKENS = 2048
GENERATION_SEED = 42
DEFAULT_HOST = "0.0.0.0"
DEFAULT_PORT = 8000
DEFAULT_MODEL_PATH = "/Users/alejandro/Code/LLMs/Qwen_TTS_CustomVoice"
DEFAULT_SPEAKER = "Ryan"
DEFAULT_LANGUAGE = "English"
DEFAULT_INSTRUCTIONS = "Clear, standard speech"
DEFAULT_TEMPERATURE = 0.6  # Lower = more stable, less "creative"
DEFAULT_TOP_P = 0.9
DEFAULT_REPETITION_PENALTY = 1.1  # Prevents stuttering/looping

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
logger = logging.getLogger("spike_qwen3_tts")


def run_server(host: str, port: int, model_path: str) -> None:
    """Runs the Qwen3-TTS CustomVoice server with an OpenAI-compatible API."""
    try:
        import gc
        import io
        import os

        # Silence HuggingFace deadlocks warnings on multiprocessing
        os.environ["TOKENIZERS_PARALLELISM"] = "false"

        import numpy as np
        import soundfile as sf
        import torch
        import uvicorn
        from fastapi import FastAPI, HTTPException, Response
        from pydantic import BaseModel, Field
        from qwen_tts import Qwen3TTSModel
    except ImportError as e:
        logger.error(f"Missing dependency for server: {e}")
        logger.error(
            "Please install: pip install qwen-tts torch soundfile"
            " fastapi uvicorn pydantic"
        )
        sys.exit(1)

    app = FastAPI(title="Qwen3-TTS CustomVoice local TTS API (OpenAI Compatible)")

    # ── Detect device and dtype ────────────────────────────────────────
    device = (
        "cuda"
        if torch.cuda.is_available()
        else "mps" if torch.backends.mps.is_available() else "cpu"
    )

    if device == "cuda":
        target_dtype = torch.bfloat16
    elif device == "mps":
        # bfloat16 is not supported on MPS; float32 is the safe fallback
        target_dtype = torch.float32
    else:
        target_dtype = torch.float32

    # Determine attention implementation
    # FlashAttention2 requires CUDA + float16/bfloat16
    attn_impl = "flash_attention_2" if device == "cuda" else "eager"

    logger.info(f"Initializing Qwen3-TTS CustomVoice from {model_path}...")
    start_load = time.time()

    model = Qwen3TTSModel.from_pretrained(
        model_path,
        device_map=f"{device}:0" if device in ("cuda", "mps") else "cpu",
        dtype=target_dtype,
        attn_implementation=attn_impl,
    )

    # Retrieve the sample rate from the model (set after from_pretrained)
    sample_rate: int = getattr(model, "sample_rate", 24000)

    logger.info(
        f"Model loaded in {time.time() - start_load:.2f}s on {device} "
        f"(dtype={target_dtype}, attn={attn_impl}, sr={sample_rate})"
    )

    @app.get("/health")
    async def health_check() -> dict[str, Any]:
        return {
            "status": "ok",
            "device": device,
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
        instruct: str,
        temperature: float = DEFAULT_TEMPERATURE,
        top_p: float = DEFAULT_TOP_P,
    ) -> tuple[list[np.ndarray], int]:
        """Generates audio for a single text segment using Qwen3-TTS CustomVoice.

        Args:
            segment: The text string to synthesize.
            speaker: Built-in speaker name (e.g. "Ryan", "Aiden").
            language: Target language (e.g. "English", "Chinese").
            instruct: Optional instruction for style control (e.g. "Speak happily").

        Returns:
            Tuple of (list of numpy wav arrays, sample_rate).
        """
        kwargs: dict[str, Any] = {
            "text": segment,
            "language": language,
            "speaker": speaker,
            "max_new_tokens": MAX_NEW_TOKENS,
            "instruct": instruct,
            "temperature": temperature,
            "top_p": top_p,
            # Crucial for hallucinations
            "repetition_penalty": DEFAULT_REPETITION_PENALTY,
            "top_k": 50,
        }

        wavs, sr = model.generate_custom_voice(**kwargs)

        # Cleanup MPS cache if applicable
        if torch.backends.mps.is_available():
            torch.mps.empty_cache()
        gc.collect()

        return wavs, sr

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
            "Processing request for voice: %s | Input length: %d, input: %s",
            request.voice,
            len(request.input),
            request.input,
        )
        total_start = time.time()

        try:
            with torch.inference_mode():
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

                # Fix seed for consistent generation
                torch.manual_seed(GENERATION_SEED)
                if torch.cuda.is_available():
                    torch.cuda.manual_seed_all(GENERATION_SEED)

                segments = _chunk_text(request.input)

                all_audio_data: list[np.ndarray] = []
                actual_sr = sample_rate

                logger.info(
                    f"Divided input into {len(segments)} segments. "
                    f"Generating audio with speaker: {speaker}..."
                )

                for i, segment in enumerate(segments):
                    seg_start = time.time()
                    logger.info(
                        f"  -> Generating segment {i+1}/{len(segments)} "
                        f"({len(segment)} chars)..."
                        f"Segment: {segment}"
                    )
                    # Adding trailing dots creates a natural decay/silence
                    wavs, sr = _generate_audio_segment(
                        segment + " . .",
                        speaker,
                        DEFAULT_LANGUAGE,
                        instruct=DEFAULT_INSTRUCTIONS,
                    )
                    # wavs is a list; take the first (single inference)
                    if wavs:
                        all_audio_data.append(wavs[0])
                    actual_sr = sr
                    logger.info(
                        "     Segment %d completed in %.2fs",
                        i + 1,
                        time.time() - seg_start,
                    )

                if all_audio_data:
                    final_audio_data = np.concatenate(all_audio_data)
                else:
                    final_audio_data = np.zeros(0, dtype=np.float32)

                # Save to buffer
                buffer = io.BytesIO()
                sf.write(buffer, final_audio_data, actual_sr, format="wav")
                buffer.seek(0)
                content = buffer.read()

                logger.info(
                    "Total generation completed in %.2fs | segments=%d | "
                    "audio_bytes=%d",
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


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(
        description="Qwen3-TTS CustomVoice local TTS API (OpenAI Compatible) spike."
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
        default="qwen3_tts_openai_output.wav",
        help="Output filename (default: qwen3_tts_openai_output.wav)",
    )

    # Help subcommand
    subparsers.add_parser("help", help="Show this help message and exit")

    args = parser.parse_args()

    if args.mode == "serve":
        run_server(args.host, args.port, args.model_path)
    elif args.mode == "call":
        block_client(args.url, args.voice, args.text, args.output)
    elif args.mode == "help":
        parser.print_help()
        print("\n--- 'serve' command arguments ---")
        serve_parser.print_help()
        print("\n--- 'call' command arguments ---")
        call_parser.print_help()
        sys.exit(0)
    else:
        parser.print_help()
        print("\n--- 'serve' command arguments ---")
        serve_parser.print_help()
        print("\n--- 'call' command arguments ---")
        call_parser.print_help()
        sys.exit(1)
