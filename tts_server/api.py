"""FastAPI Web Server exposing OpenAI-compatible speech endpoint."""

import io
import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Literal

import numpy as np
import soundfile as sf
from fastapi import FastAPI, HTTPException, Response
from pydantic import BaseModel, Field

from tts_server.config import settings
from tts_server.engine import Qwen3TTSEngine
from tts_server.quality_control import GatedAudioSynthesizer, load_gold_f0
from tts_server.utils import concatenate_audio, create_silence, parse_input_text

logger = logging.getLogger("tts_server.api")


# Instantiate singletons
engine = Qwen3TTSEngine()
gold_f0 = -1.0


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncGenerator[None, None]:
    """Context manager handling startup and shutdown lifecycles."""
    global gold_f0
    gold_f0 = load_gold_f0()
    yield


app = FastAPI(
    title="Qwen3-TTS CustomVoice MLX local TTS API (OpenAI Compatible)",
    lifespan=lifespan,
)


class OpenAITTSRequest(BaseModel):
    """OpenAI-compatible Text-To-Speech request body schema."""

    model: str = Field(default="tts-1")
    # Generous cap (above the largest legitimate roundup script) so a single
    # request cannot trigger unbounded generation work/memory.
    input: str = Field(..., max_length=100_000)
    voice: str = Field(default=settings.DEFAULT_SPEAKER)
    response_format: Literal["wav"] = Field(default="wav")
    speed: float = Field(default=1.0, gt=0.0, le=4.0)


@app.get("/health")
def health_check() -> dict[str, Any]:
    """Endpoint returning server health and configuration details."""
    sr = engine.sample_rate if engine.model is not None else 24000
    return {
        "status": "ok",
        # Folder name only — never leak absolute filesystem paths.
        "model": Path(settings.MODEL_PATH).name,
        "sample_rate": sr,
        "supported_speakers": sorted(settings.SUPPORTED_SPEAKERS),
    }


@app.post("/v1/audio/speech")
async def generate_speech(request: OpenAITTSRequest) -> Response:
    """Synthesizes dialogue turns or plain text, gating on speed and pitch."""
    logger.info(
        "Processing request for voice: %s | Input length: %d",
        request.voice,
        len(request.input),
    )

    try:
        segments = parse_input_text(request.input)

        # Script text can be long/sensitive; keep it to a truncated DEBUG preview
        full_script = " ".join(seg["text"] for seg in segments)
        logger.debug("Script preview: %s", full_script[:200])

        synthesizer = GatedAudioSynthesizer(engine, gold_f0=gold_f0)

        all_audio_data: list[np.ndarray] = []
        actual_sr = engine.sample_rate
        previous_pause_ms = 0

        for i, segment_data in enumerate(segments):
            text = segment_data["text"]
            current_pause_ms = segment_data.get("pause_ms", 700)

            logger.info(
                "  -> Generating segment %d/%d (%d chars)",
                i + 1,
                len(segments),
                len(text),
            )

            wavs, sr, speed, seg_duration = synthesizer.generate_segment_with_retry(
                segment=text,
                speaker=request.voice,
                segment_index=i,
            )

            # Insert synthetic pause between consecutive segments
            if len(all_audio_data) > 0 and previous_pause_ms > 0:
                silence = create_silence(previous_pause_ms, actual_sr)
                all_audio_data.append(silence)

            if wavs:
                all_audio_data.extend(wavs)

            actual_sr = sr
            previous_pause_ms = current_pause_ms

        # Insert trailing pause if audio was generated
        if all_audio_data and previous_pause_ms > 0:
            silence = create_silence(previous_pause_ms, actual_sr)
            all_audio_data.append(silence)

        final_audio_data = concatenate_audio(all_audio_data)

        # Write numpy array as raw WAV format to bytes buffer
        buffer = io.BytesIO()
        sf.write(buffer, final_audio_data, actual_sr, format="wav")
        buffer.seek(0)
        content = buffer.read()

        logger.info(
            "Speech generation complete. Generated %d bytes of audio.", len(content)
        )
        return Response(content=content, media_type="audio/wav")

    except Exception as e:
        logger.exception("TTS generation failed")
        # Generic message to clients; details stay in the server log.
        raise HTTPException(status_code=500, detail="TTS generation failed") from e
