"""CLI Entrypoint for the Qwen3-TTS Standalone Server."""

import argparse
import logging
import sys
import time
from pathlib import Path

# Add the parent directory to sys.path so 'tts_server' package is resolvable
# when executing this script directly from within the tts_server directory.
current_file = Path(__file__).resolve()
parent_dir = str(current_file.parent.parent)
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

from tts_server.config import settings  # noqa: E402

# Setup standard formatting for logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("tts_server.cli")


def run_server(host: str, port: int, model_path: str) -> None:
    """Starts the FastAPI web server."""
    try:
        import uvicorn
    except ImportError:
        logger.error("Missing 'uvicorn'. Please pip install uvicorn.")
        sys.exit(1)

    # Dynamic overrides of config
    settings.HOST = host
    settings.PORT = port
    settings.MODEL_PATH = model_path

    logger.info("Starting uvicorn server on %s:%d...", host, port)
    uvicorn.run("tts_server.api:app", host=host, port=port, log_level="info")


def run_client_call(base_url: str, voice: str, text: str, output_file: str) -> None:
    """Sends a test synthesis request to the running server."""
    try:
        import httpx
        from openai import OpenAI
    except ImportError:
        logger.error("Missing 'httpx' or 'openai'. Please install them.")
        sys.exit(1)

    health_url = base_url.replace("/v1", "/health")
    logger.info("Checking server health at %s...", health_url)
    try:
        with httpx.Client() as h_client:
            h_resp = h_client.get(health_url)
            h_resp.raise_for_status()
            logger.info("Server health check OK: %s", h_resp.json())
    except Exception as e:
        logger.error("Server health check failed: %s", e)
        logger.info("Please make sure the server is running on that port.")
        return

    logger.info("Sending OpenAI-compatible request to %s/audio/speech...", base_url)
    client = OpenAI(
        base_url=base_url,
        api_key="not-needed",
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
        logger.error("TTS call failed: %s", e)


def run_pitch_analysis(audio_path: str, gold_path: str, tolerance: float) -> None:
    """Compares the pitch of a generated audio file to the gold reference."""
    try:
        import soundfile as sf
    except ImportError:
        logger.error("Missing 'soundfile'. Please install PySoundFile.")
        sys.exit(1)

    from tts_server.quality_control import analyze_pitch, compare_pitch

    if not Path(audio_path).exists():
        logger.error("Audio file not found: %s", audio_path)
        sys.exit(1)

    if not Path(gold_path).exists():
        logger.error("Gold reference file not found: %s", gold_path)
        sys.exit(1)

    logger.info("Analyzing pitch for: %s against %s", audio_path, gold_path)
    try:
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
            sys.exit(1)

        logger.info("Generated Audio F0: %.2f Hz", f0)
        logger.info("Gold Reference F0:  %.2f Hz", gold_f0)

        diff = abs(f0 - gold_f0)
        passed = compare_pitch(f0, gold_f0, tolerance)

        logger.info("Difference:         %.2f Hz", diff)
        logger.info("Tolerance limit:    %.2f Hz", tolerance)
        logger.info("Result:             %s", "✅ PASS" if passed else "❌ FAIL")

        if not passed:
            sys.exit(2)
    except Exception as e:
        logger.error("Error during analysis: %s", e)
        sys.exit(1)


def main() -> None:
    """Main CLI entrypoint parser routing execution."""
    parser = argparse.ArgumentParser(
        description="Qwen3-TTS CustomVoice MLX local TTS CLI interface."
    )
    subparsers = parser.add_subparsers(dest="mode", help="Subcommand to execute")

    # Serve Command
    serve_parser = subparsers.add_parser("serve", help="Start the local TTS server")
    serve_parser.add_argument(
        "--host",
        type=str,
        default=settings.HOST,
        help=f"Host to bind (default: {settings.HOST})",
    )
    serve_parser.add_argument(
        "--port",
        type=int,
        default=settings.PORT,
        help=f"Port to bind (default: {settings.PORT})",
    )
    serve_parser.add_argument(
        "--model-path",
        type=str,
        default=settings.MODEL_PATH,
        help=f"Path to Qwen3-TTS model weights (default: {settings.MODEL_PATH})",
    )

    # Call Command
    call_parser = subparsers.add_parser(
        "call", help="Send a test dialogue/text request to the server"
    )
    call_parser.add_argument(
        "--url",
        type=str,
        default=f"http://localhost:{settings.PORT}/v1",
        help=f"Server base URL (default: http://localhost:{settings.PORT}/v1)",
    )
    call_parser.add_argument(
        "--voice",
        type=str,
        default=settings.DEFAULT_SPEAKER,
        help=(
            f"Speaker voice (default: {settings.DEFAULT_SPEAKER}). "
            f"Options: {', '.join(sorted(settings.SUPPORTED_SPEAKERS))}"
        ),
    )
    call_parser.add_argument(
        "--text",
        type=str,
        default="Welcome to the HackerNews weekly podcast.",
        help="Text/dialogue JSON to synthesize",
    )
    call_parser.add_argument(
        "--output",
        type=str,
        default="qwen3_tts_mlx_openai_output.wav",
        help="Output audio path (default: qwen3_tts_mlx_openai_output.wav)",
    )

    # Analyze Command
    analyze_parser = subparsers.add_parser(
        "analyze", help="Compare pitch of a WAV file against the gold reference"
    )
    analyze_parser.add_argument(
        "--audio",
        type=str,
        required=True,
        help="Path to generated WAV file to analyze",
    )
    analyze_parser.add_argument(
        "--gold",
        type=str,
        default=settings.GOLD_REFERENCE_PATH,
        help=f"Path to gold reference WAV (default: {settings.GOLD_REFERENCE_PATH})",
    )
    analyze_parser.add_argument(
        "--tolerance",
        type=float,
        default=settings.PITCH_TOLERANCE_HZ,
        help=f"Pitch tolerance in Hz (default: {settings.PITCH_TOLERANCE_HZ})",
    )

    # Help Command
    subparsers.add_parser("help", help="Show CLI subcommands instructions")

    args = parser.parse_args()

    if args.mode == "serve":
        run_server(args.host, args.port, args.model_path)
    elif args.mode == "call":
        run_client_call(args.url, args.voice, args.text, args.output)
    elif args.mode == "analyze":
        run_pitch_analysis(args.audio, args.gold, args.tolerance)
    elif args.mode == "help" or args.mode is None:
        parser.print_help()
        print("\n--- 'serve' subcommand help ---")
        serve_parser.print_help()
        print("\n--- 'call' subcommand help ---")
        call_parser.print_help()
        print("\n--- 'analyze' subcommand help ---")
        analyze_parser.print_help()
        sys.exit(0)


if __name__ == "__main__":
    main()
