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

import sys


def run_server() -> None:
    try:
        import gc
        import io
        import os

        # Aggressively release MPS memory back to the OS instead of caching it
        os.environ["PYTORCH_MPS_HIGH_WATERMARK_RATIO"] = "0.0"
        # Silence HuggingFace deadlocks warnings on multiprocessing
        os.environ["TOKENIZERS_PARALLELISM"] = "false"

        import numpy as np
        import soundfile as sf
        import torch
        import uvicorn
        from fastapi import FastAPI, Response
        from pydantic import BaseModel, Field

        # Import VibeVoice specific processor and model
        from vibevoice.modular.modeling_vibevoice_inference import (
            VibeVoiceForConditionalGenerationInference,
        )
        from vibevoice.processor import VibeVoiceProcessor
    except ImportError as e:
        print(f"Missing dependency for server: {e}")
        print(
            "Please install: pip install torch transformers"
            " soundfile fastapi uvicorn pydantic"
        )
        sys.exit(1)

    app = FastAPI(title="VibeVoice local TTS API (OpenAI Compatible)")

    print("Initializing VibeVoice-1.5B Model...")
    device = (
        "cuda"
        if torch.cuda.is_available()
        else "mps" if torch.backends.mps.is_available() else "cpu"
    )
    model_path = "/Users/alejandro/Code/LLMs/VibeVoice"

    print("Loading processor...")
    processor = VibeVoiceProcessor.from_pretrained(model_path)
    print("Loading model...")
    if device == "cuda":
        target_dtype = torch.float16
    elif device == "mps":
        # Fall back to float32 on MPS because bfloat16/float16 causes NaNs
        # in multinomial during generation
        target_dtype = torch.float32

    model = VibeVoiceForConditionalGenerationInference.from_pretrained(
        model_path,
        torch_dtype=target_dtype,
        low_cpu_mem_usage=True,
    ).to(device)
    model.eval()

    def _chunk_text(text: str) -> list[str]:
        return [p.strip() for p in text.split("\n") if p.strip()]

    from typing import Any

    def _generate_audio_segment(segment: str, voice_path: str | None) -> Any:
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
            max_new_tokens=4096,  # Set a sane limit per chunk
            use_cache=True,  # CRITICAL: This reuses previous math
            cfg_scale=1.3,
            temperature=0.7,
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
        print(f"Processing request for: {request.voice}")

        # 1. Use inference_mode to strictly prevent memory growth from graphs
        with torch.inference_mode():
            # Determine voice sample path
            from pathlib import Path

            voice_path_obj = Path(f"scripts/voices/{request.voice}.wav")
            if not voice_path_obj.exists():
                print(
                    f"⚠️ Voice sample not found at {voice_path_obj},"
                    " using first available."
                )
                voices_dir = Path("scripts/voices")
                available_voices = [
                    f for f in voices_dir.iterdir() if f.suffix == ".wav"
                ]
                voice_path: str | None = (
                    str(available_voices[0]) if available_voices else None
                )
            else:
                voice_path = str(voice_path_obj)

            # Fix seed for consistent generation
            torch.manual_seed(42)
            if torch.cuda.is_available():
                torch.cuda.manual_seed_all(42)

            segments = _chunk_text(request.input)

            all_audio_data = []

            print(
                f"Divided input into {len(segments)} segments. "
                f"Generating Audio using voice: {voice_path}..."
            )

            for i, segment in enumerate(segments):
                print(
                    f"  -> Generating segment {i+1}/{len(segments)} "
                    f"({len(segment)} chars)..."
                )
                audio_data = _generate_audio_segment(segment, voice_path)
                all_audio_data.append(audio_data)

            sample_rate = 24000  # Standard for VibeVoice

            if all_audio_data:
                final_audio_data = np.concatenate(all_audio_data)
            else:
                # Fallback to empty audio if input was empty
                final_audio_data = np.zeros(0, dtype=np.float32)

            # Save to buffer
            buffer = io.BytesIO()
            sf.write(buffer, final_audio_data, sample_rate, format="wav")
            buffer.seek(0)
            content = buffer.read()

            return Response(content=content, media_type="audio/wav")

    uvicorn.run(app, host="0.0.0.0", port=8000)


def block_client() -> None:
    try:
        import httpx
        from openai import OpenAI
    except ImportError:
        print("Missing 'openai'. Please pip install openai.")
        sys.exit(1)

    print(
        "Sending OpenAI-compatible request to http://localhost:8000/v1/audio/speech..."
    )

    # We point the standard OpenAI client at our local server
    client = OpenAI(
        base_url="http://localhost:8000/v1",
        api_key="not-needed",  # Local API doesn't need a real key
        http_client=httpx.Client(),
    )

    try:
        response = client.audio.speech.create(
            model="vibevoice-1.5b",
            voice="en-Frank_man",  # VibeVoice speaker ID — maps to a .wav sample
            input="Wellcome to the microsoft call center, how can i help you?",
        )

        output_file = "vibevoice_openai_output.wav"
        response.stream_to_file(output_file)

        print(f"✅ Success! Audio saved to {output_file}")
    except Exception as e:
        print(f"❌ Error: {e}")
        print(
            "Make sure the server is running via"
            " 'python scripts/spike_vibevoice.py serve'"
        )


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in ["serve", "call"]:
        print("Usage: python scripts/spike_vibevoice.py [serve|call]")
        sys.exit(1)

    mode = sys.argv[1]
    if mode == "serve":
        run_server()
    elif mode == "call":
        block_client()
