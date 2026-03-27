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
        import io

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
    model = VibeVoiceForConditionalGenerationInference.from_pretrained(
        model_path,
        torch_dtype=torch.float16 if device in ["cuda", "mps"] else torch.float32,
    ).to(device)

    print("✅ Model loaded successfully and ready for requests.")

    # Standard OpenAI TTS Request Schema
    class OpenAITTSRequest(BaseModel):
        model: str = Field(default="tts-1")
        input: str
        voice: str = Field(default="alloy")
        response_format: str = Field(default="mp3")
        speed: float = Field(default=1.0)

    @app.post("/v1/audio/speech")
    async def generate_speech(request: OpenAITTSRequest) -> Response:
        print(
            f"Received OpenAI-style request for voice '{request.voice}':"
            f" '{request.input[:50]}...'"
        )

        # Determine voice sample path
        from pathlib import Path

        voice_path_obj = Path(f"scripts/voices/{request.voice}.wav")
        if not voice_path_obj.exists():
            print(
                f"⚠️ Voice sample not found at {voice_path_obj},"
                " using first available."
            )
            voices_dir = Path("scripts/voices")
            available_voices = [f for f in voices_dir.iterdir() if f.suffix == ".wav"]
            voice_path: str | None = (
                str(available_voices[0]) if available_voices else None
            )
        else:
            voice_path = str(voice_path_obj)

        # Fix seed for consistent generation
        torch.manual_seed(42)
        if torch.cuda.is_available():
            torch.cuda.manual_seed_all(42)

        # Format script for VibeVoice — "Speaker 1" is normalised to index 0,
        # matching the first provided voice sample.
        script = f"Speaker 1: {request.input}"

        # Prepare inputs with voice samples for cloning
        voice_samples = [voice_path] if voice_path else None

        # Process inputs
        inputs = processor(
            text=script, voice_samples=voice_samples, return_tensors="pt"
        )
        inputs = {
            k: v.to(device) if isinstance(v, torch.Tensor) else v
            for k, v in inputs.items()
        }

        # Generate Audio
        print(f"Generating Audio using voice: {voice_path}...")

        # Using official recommended parameters for VibeVoice-1.5B
        outputs = model.generate(
            **inputs,
            tokenizer=processor.tokenizer,
            max_length=1024,
            show_progress_bar=True,
            cfg_scale=1.3,  # Official default
            temperature=0.8,  # Slightly lower for more stability
            do_sample=True,  # Essential for natural speech
        )
        audio_tensor = outputs.speech_outputs[0]

        # Determine sample rate and get byte array
        sample_rate = (
            processor.audio_processor.sampling_rate
            if hasattr(processor, "audio_processor")
            else 24000
        )
        audio_data = audio_tensor.view(-1).cpu().float().numpy()

        buffer = io.BytesIO()
        sf.write(buffer, audio_data, sample_rate, format="wav")
        buffer.seek(0)

        return Response(content=buffer.read(), media_type="audio/wav")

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
