# Qwen3-TTS MLX Gated Local Server

A standalone, modular, and quality-gated local Text-To-Speech server optimized for Apple Silicon using MLX. It exposes an OpenAI-compatible API format, making it drop-in ready for local pipeline agent integrations.

## Features

- **OpenAI Compatible**: Exposes `/v1/audio/speech` and `/health` routes.
- **Dynamic Dialogue Parsing**: Automatically parses structured JSON dialogue blocks or plain text, generating customizable synthetic pauses between speakers.
- **Pitch-Gated Retry Loop**: Analyzes generated speed (characters/second) and checks pitch correctness (yin F0 analysis using `librosa`) against a gold standard reference waveform. Performs up to 20 attempts, selecting the best match using a robust priority selection hierarchy.
- **Lazy Loading**: Delays heavy weights loading until the first request.
- **Mac & Non-Mac Support**: Dynamically intercepts hardware imports so CLI helpers and tests can run gracefully without Apple Silicon / MLX installed.

---

## Installation

To run in standalone mode, install the package and its dependencies.

```bash
# Clone and navigate to the directory
cd tts_server

# Install core dependencies
pip install .

# Install MLX (Requires macOS and Apple Silicon)
pip install ".[mlx]"

# Install development dependencies
pip install ".[dev]"
```

---

## Configuration

The application is configurable using environment variables (or a `.env` file) prefixed with `TTS_SERVER_`:

| Variable | Default Value | Description |
|----------|---------------|-------------|
| `TTS_SERVER_HOST` | `0.0.0.0` | Host address to bind the API server |
| `TTS_SERVER_PORT` | `8000` | Port address to bind the API server |
| `TTS_SERVER_MODEL_PATH` | `/Users/alejandro/Code/LLMs/Qwen_TTS_CustomVoice_MLX` | Path to MLX CustomVoice weights folder |
| `TTS_SERVER_GOLD_REFERENCE_PATH` | `qwen3_tts_openai_output.wav` | Path to the gold reference audio WAV file |
| `TTS_SERVER_PITCH_TOLERANCE_HZ` | `10.0` | Permitted Hz deviation from the gold pitch |
| `TTS_SERVER_SPEED_THRESHOLD` | `13.0` | Optimal speech threshold in characters per second |
| `TTS_SERVER_MAX_RETRIES` | `20` | Max attempts to generate a conforming audio segment |

---

## CLI Usage

Run the server module directly from your terminal using subcommands:

```bash
# Setup python path to root if running outside pip install
export PYTHONPATH=.

# Show help
python main.py --help
```

### 1. Serve
Start the local FastAPI server:
```bash
python main.py serve --host 127.0.0.1 --port 8000 --model-path /path/to/qwen3_weights
```

### 2. Call
Send a test generation request to the running server:
```bash
python main.py call --voice ryan --text "Hello world" --output output.wav
```

### 3. Analyze
Compare a generated WAV file's pitch against the gold reference file:
```bash
python main.py analyze --audio output.wav --gold reference.wav --tolerance 12.0
```

---

## Running Tests

Unit tests are written using `pytest` and utilize mocks for metal hardware / MLX inference dependencies:

```bash
# Run the test suite
pytest tests/ -v
```
