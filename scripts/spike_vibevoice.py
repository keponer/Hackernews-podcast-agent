#!/usr/bin/env python3
"""
Spike: VibeVoice-1.5B TTS Local HTTP Server (OpenAI Compatible)

This script demonstrates running VibeVoice-1.5B behind an HTTP server that
mimics the standard OpenAI Text-to-Speech API (`/v1/audio/speech`).

By building or using an OpenAI-compatible endpoint, our agent code can
use standard libraries (like the `openai` Python package) and we can easily swap
this spike out later for a dedicated server tool like LocalAI or openedai-speech.

Usage:
  pip install torch transformers soundfile fastapi uvicorn requests openai

  # Terminal 1 (Start Server):
  python scripts/spike_vibevoice.py serve

  # Terminal 2 (Test Client):
  python scripts/spike_vibevoice.py call
"""

import logging
import sys
import time

# ── Constants ──────────────────────────────────────────────────────────

SAMPLE_RATE = 24000
MAX_NEW_TOKENS = 4096
GENERATION_SEED = 42
DEFAULT_CFG_SCALE = 1.3
DEFAULT_TEMPERATURE = 0.7
DEFAULT_HOST = "0.0.0.0"
DEFAULT_PORT = 8000
DEFAULT_MODEL_PATH = "/Users/alejandro/Code/LLMs/VibeVoice"
DEFAULT_VOICES_DIR = "scripts/voices"

# ── Logging ────────────────────────────────────────────────────────────

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger("spike_vibevoice")


def run_server(host: str, port: int, model_path: str, voices_dir_path: str) -> None:
    """Runs the VibeVoice TTS server with an OpenAI-compatible API."""
    try:
        import gc
        import io
        import os
        from pathlib import Path
        from typing import Any

        # Aggressively release MPS memory back to the OS instead of caching it
        os.environ["PYTORCH_MPS_HIGH_WATERMARK_RATIO"] = "0.0"
        # Silence HuggingFace deadlocks warnings on multiprocessing
        os.environ["TOKENIZERS_PARALLELISM"] = "false"

        import numpy as np
        import soundfile as sf
        import torch
        import uvicorn
        from fastapi import FastAPI, HTTPException, Response
        from pydantic import BaseModel, Field

        # Import VibeVoice specific processor and model
        from vibevoice.modular.modeling_vibevoice_inference import (
            VibeVoiceForConditionalGenerationInference,
        )
        from vibevoice.processor import VibeVoiceProcessor
    except ImportError as e:
        logger.error(f"Missing dependency for server: {e}")
        logger.error(
            "Please install: pip install torch transformers"
            " soundfile fastapi uvicorn pydantic"
        )
        sys.exit(1)

    app = FastAPI(title="VibeVoice local TTS API (OpenAI Compatible)")

    @app.get("/health")
    async def health_check() -> dict[str, Any]:
        return {
            "status": "ok",
            "device": device,
            "model": model_path,
            "sample_rate": SAMPLE_RATE,
        }

    logger.info(f"Initializing VibeVoice-1.5B Model from {model_path}...")
    start_load = time.time()
    device = (
        "cuda"
        if torch.cuda.is_available()
        else "mps" if torch.backends.mps.is_available() else "cpu"
    )

    logger.info("Loading processor...")
    processor = VibeVoiceProcessor.from_pretrained(model_path)
    logger.info("Loading model...")
    if device == "cuda":
        target_dtype = torch.float16
    elif device == "mps":
        # Fall back to float32 on MPS because bfloat16/float16 causes NaNs
        # in multinomial during generation
        target_dtype = torch.float32
    else:
        # Default for CPU
        target_dtype = torch.float32

    model = VibeVoiceForConditionalGenerationInference.from_pretrained(
        model_path,
        torch_dtype=target_dtype,
        low_cpu_mem_usage=True,
    ).to(device)
    model.eval()
    logger.info(f"Model loaded in {time.time() - start_load:.2f}s on {device}")

    def _chunk_text(text: str) -> list[str]:
        """Splits text into smaller chunks for better generation stability."""
        return [p.strip() for p in text.split("\n") if p.strip()]

    def _generate_audio_segment(segment: str, voice_path: str | None) -> Any:
        """Generates audio for a single text segment using the VibeVoice model.

        Args:
            segment: The text string to synthesize.
            voice_path: Path to the reference voice sample .wav file.

        Returns:
            Numpy array containing the synthesized audio samples.
        """
        script = segment
        voice_samples = [voice_path] if voice_path else None

        inputs = processor(
            text=script, voice_samples=voice_samples, return_tensors="pt"
        )
        inputs = {
            k: (
                (
                    v.to(device, dtype=target_dtype)
                    if v.is_floating_point()
                    else v.to(device)
                )
                if isinstance(v, torch.Tensor)
                else v
            )
            for k, v in inputs.items()
        }

        outputs = model.generate(
            **inputs,
            tokenizer=processor.tokenizer,
            max_new_tokens=MAX_NEW_TOKENS,
            use_cache=True,  # CRITICAL: This reuses previous math
            cfg_scale=DEFAULT_CFG_SCALE,
            temperature=DEFAULT_TEMPERATURE,
            do_sample=True,
        )

        audio_tensor = outputs.speech_outputs
        if isinstance(audio_tensor, (list, tuple)):
            audio_tensor = audio_tensor[0]
        audio_data = audio_tensor.view(-1).cpu().float().numpy()

        # CLEANUP: This is the critical part per segment
        # Delete large objects explicitly
        del outputs
        del audio_tensor
        del inputs

        # Clear the Mac-specific MPS cache
        if torch.backends.mps.is_available():
            torch.mps.empty_cache()

        # Force Python to clean up any leftover references
        gc.collect()

        return audio_data

    # Standard OpenAI TTS Request Schema
    class OpenAITTSRequest(BaseModel):
        model: str = Field(default="tts-1")
        input: str
        voice: str = Field(default="alloy")
        response_format: str = Field(default="mp3")
        speed: float = Field(default=1.0)

    @app.post("/v1/audio/speech")
    async def generate_speech(request: OpenAITTSRequest) -> Response:
        logger.info(
            "Processing request for voice: %s | Input length: %d",
            request.voice,
            len(request.input),
        )
        total_start = time.time()

        try:
            # 1. Use inference_mode to strictly prevent memory growth from graphs
            with torch.inference_mode():
                # Determine voice sample path
                v_dir = Path(voices_dir_path)
                voice_path_obj = v_dir / f"{request.voice}.wav"
                if not voice_path_obj.exists():
                    logger.warning(
                        f"Voice sample not found at {voice_path_obj},"
                        " using first available."
                    )
                    available_voices = [
                        f for f in v_dir.iterdir() if f.suffix == ".wav"
                    ]
                    voice_path: str | None = (
                        str(available_voices[0]) if available_voices else None
                    )
                else:
                    voice_path = str(voice_path_obj)

                # Fix seed for consistent generation
                torch.manual_seed(GENERATION_SEED)
                if torch.cuda.is_available():
                    torch.cuda.manual_seed_all(GENERATION_SEED)

                segments = _chunk_text(request.input)

                all_audio_data = []

                logger.info(
                    f"Divided input into {len(segments)} segments. "
                    f"Generating Audio using voice: {voice_path}..."
                )

                for i, segment in enumerate(segments):
                    seg_start = time.time()
                    logger.info(
                        f"  -> Generating segment {i + 1}/{len(segments)} "
                        f"({len(segment)} chars)..."
                    )
                    audio_data = _generate_audio_segment(segment, voice_path)
                    all_audio_data.append(audio_data)
                    logger.info(
                        "     Segment %d completed in %.2fs",
                        i + 1,
                        time.time() - seg_start,
                    )

                if all_audio_data:
                    final_audio_data = np.concatenate(all_audio_data)
                else:
                    # Fallback to empty audio if input was empty
                    final_audio_data = np.zeros(0, dtype=np.float32)

                # Save to buffer
                buffer = io.BytesIO()
                sf.write(buffer, final_audio_data, SAMPLE_RATE, format="wav")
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
            model="vibevoice-1.5b",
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
        description="VibeVoice local TTS API (OpenAI Compatible) spike script."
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
        help=f"Path to VibeVoice model (default: {DEFAULT_MODEL_PATH})",
    )
    serve_parser.add_argument(
        "--voices-dir",
        type=str,
        default=DEFAULT_VOICES_DIR,
        help=f"Path to voice samples directory (default: {DEFAULT_VOICES_DIR})",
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
        default="en-Frank_man",
        help="Speaker voice (default: en-Frank_man)",
    )
    call_parser.add_argument(
        "--text",
        type=str,
        default="Wellcome to the microsoft call center, how can i help you?",
        help="Text to synthesize",
    )
    call_parser.add_argument(
        "--output",
        type=str,
        default="vibevoice_openai_output.wav",
        help="Output filename (default: vibevoice_openai_output.wav)",
    )

    # Help subcommand
    subparsers.add_parser("help", help="Show this help message and exit")

    args = parser.parse_args()

    if args.mode == "serve":
        run_server(args.host, args.port, args.model_path, args.voices_dir)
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
