# Setting up VibeVoice TTS (alternative TTS backend)

> The bundled TTS server in [`tts_server/`](../tts_server/README.md) (Qwen3-TTS
> via MLX) is the default. This guide covers VibeVoice as an alternative
> backend: run any OpenAI-compatible VibeVoice server locally and point
> `TTS_ENDPOINT` / `TTS_VOICE` in `.env` at it.

VibeVoice is a powerful frontier open-source TTS model that can generate up to 90 minutes of multi-speaker audio. Because it uses a specialized tokenization and diffusion architecture, it cannot be loaded using the standard Hugging Face `transformers` pipeline.

Here is the step-by-step guide to setting up and running VibeVoice for the HackerNews Podcast Agent.

## 1. Download the Weights

You need to download the base weights for VibeVoice-1.5B from Hugging Face. We recommend storing it alongside your other local LLMs.

1. Go to `https://huggingface.co/microsoft/VibeVoice`
2. Clone the repository or download all `.safetensors` model files and configuration files.
3. Store them in a local directory, e.g., `./models/VibeVoice` (any path works; `models/` is gitignored).

## 2. Install the Official Python Package

You **must** install the official VibeVoice python package. The base Hugging Face `transformers` library does not currently include the `vibevoice` architecture.

Run the following command in your virtual environment:
```bash
source .venv/bin/activate
pip install git+https://github.com/vibevoice-community/VibeVoice.git
```

## 3. Using VibeVoice in Code

VibeVoice requires you to explicitly use their processor and inference classes. **Do not use `pipeline("text-to-audio")`**.

Instead, load the model using `VibeVoiceProcessor`:

```python
import torch
from vibevoice.processor import VibeVoiceProcessor
from vibevoice.modular.modeling_vibevoice_inference import VibeVoiceForConditionalGenerationInference

model_path = "./models/VibeVoice"

# 1. Load the Processor
processor = VibeVoiceProcessor.from_pretrained(model_path)

# 2. Load the Model
device = "mps" if torch.backends.mps.is_available() else "cpu"
model = VibeVoiceForConditionalGenerationInference.from_pretrained(
    model_path,
    torch_dtype=torch.float16 if device == "mps" else torch.float32,
).to(device)

# 3. Prepare inputs with voice samples for cloning
#    (point at your own voice-sample WAVs; none are shipped with this repo)
voice_path = "./models/voices/en-Frank_man.wav"
voice_samples = [voice_path]

# Format script for VibeVoice - Using "Speaker 1" which the processor 
# will normalize to 0, matching the first provided voice sample.
script = "Speaker 1: Hello from VibeVoice!"
inputs = processor(text=script, voice_samples=voice_samples, return_tensors="pt")
inputs = {k: v.to(device) if isinstance(v, torch.Tensor) else v for k, v in inputs.items()}

# 4. Generate audio using official recommended parameters
outputs = model.generate(
    **inputs, 
    tokenizer=processor.tokenizer, 
    max_length=1024,
    show_progress_bar=True,
    cfg_scale=1.3,      # Official default
    temperature=0.8,    # Slightly lower for more stability
    do_sample=True      # Essential for natural speech
)

# 5. Extract raw numpy array
audio_tensor = outputs.speech_outputs[0]
audio_data = audio_tensor.view(-1).cpu().float().numpy()
```

## 4. Serving VibeVoice to the pipeline

Wrap the inference code above in any OpenAI-compatible HTTP server exposing
`POST /v1/audio/speech`, or reuse an existing community server. Then configure
the pipeline in `.env`:

```bash
TTS_ENDPOINT=http://localhost:<port>/v1
TTS_MODEL=vibevoice-1.5b
TTS_VOICE=<your-voice-sample-name>
```

Like the bundled `tts_server/`, such a server has no authentication — keep it
bound to loopback.
