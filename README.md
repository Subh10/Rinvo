# Rinvo v0.6.0

**Give your words a voice.**

Rinvo is an open-source, self-hostable text-to-speech (TTS) API and developer toolkit powered by Kokoro-82M.

It provides a Python interface, REST API, command-line interface, and optional browser demo. Model assets are downloaded automatically on first use and verified using SHA-256 checksums.

## Features

- Kokoro-82M speech synthesis.
- Automatic first-startup model and voice downloads.
- SHA-256 verification of downloaded model assets.
- FastAPI REST API.
- Command-line interface.
- Optional Gradio browser demo.
- WAV audio output.
- Configurable voices and speech speed.
- Lazy model initialization.
- Persistent local model cache.
- Pytest test suite.

## Requirements

- Python 3.11 or 3.12.
- Internet connection on first model download.
- Sufficient disk space for model assets.
- CPU or compatible CUDA-enabled environment.

## Installation

Clone the repository:

```bash
git clone https://github.com/Subh10/Rinvo.git
cd Rinvo
```

Create and activate a virtual environment:

```bash
python -m venv .venv

# macOS/Linux
source .venv/bin/activate

# Windows PowerShell
.venv\Scripts\Activate.ps1
```

Install the package:

```bash
pip install -e .
```

For development and testing:

```bash
pip install -e “.[dev]”
```

For additional multilingual pronunciation support:

```bash
pip install -e “.[multi]”
```

For the optional browser demo:

```bash
pip install -e “.[demo]”
```

To install all optional components:

```bash
pip install -e “.[dev,multi,demo]”
```

## Model downloads

Rinvo automatically downloads the required Kokoro model and voice archive when speech synthesis is first requested.

The downloaded assets are:

- Kokoro FP32 model, by default.
- Voice embeddings archive.

Downloads are verified against their configured SHA-256 checksums before being accepted.

The default cache directory is:

```text
~/.cache/rinvo
```

You can change the cache directory using `RINVO_CACHE_DIR`.

To download and verify the model before generating speech:

```bash
rinvo download
```

You do not need to manually install model files.

## Quick start

Start the API:

```bash
uvicorn rinvo.api:app —host 127.0.0.1 —port 8000
```

Open the interactive API documentation:

```text
http://127.0.0.1:8000/docs
```

Health endpoint:

```text
http://127.0.0.1:8000/health
```

### Generate speech

```bash
curl -X POST http://127.0.0.1:8000/v1/audio/speech \
  -H “Content-Type: application/json” \
  -d ‘{“input”:”Welcome to Rinvo.”,”response_format”:”wav”}’ \
  —output rinvo.wav
```

Successful requests return WAV audio.

## Command-line interface

Rinvo provides the following commands:

Download and verify model assets:

```bash
rinvo download
```

List available voices:

```bash
rinvo voices
```

Generate a WAV file:

```bash
rinvo say “Welcome to Rinvo.” -o welcome.wav
```

Choose a voice and speech speed:

```bash
rinvo say “Hello there.” —voice af_bella —speed 1.0 -o hello.wav
```

Start the API:

```bash
rinvo serve
```

## API reference

### POST /v1/audio/speech

Generate speech from text.

Request:

```json
{
  “input”: “Welcome to Rinvo.”,
  “response_format”: “wav”,
  “voice”: “af_bella”,
  “speed”: 1.0
}
```

Parameters:

| Parameter | Description |
|—|—|
| input | Text to synthesize |
| response_format | WAV output |
| voice | Optional Kokoro voice identifier |
| speed | Speech speed from 0.5 to 2.0 |

Successful responses return `audio/wav`.

### GET /health

Returns process-level service health and configured backend information. It does not guarantee that model initialization or speech generation has succeeded.

### GET /v1/models

Returns the configured model and backend identifiers.

## Configuration

Rinvo uses environment variables with the `RINVO_` prefix.

| Variable | Default | Purpose |
|—|—|—|
| RINVO_BACKEND | kokoro | Speech backend |
| RINVO_MODEL_ID | kokoro-82m | Model identifier |
| RINVO_DEVICE | auto | Device preference setting |
| RINVO_PRECISION | fp32 | Model precision: fp32 or int8 |
| RINVO_CACHE_DIR | ~/.cache/rinvo | Model cache directory |
| RINVO_DEFAULT_VOICE | empty | Optional default voice |
| RINVO_MAX_TEXT_CHARS | 5000 | Maximum input length |
| RINVO_HOST | 127.0.0.1 | API host |
| RINVO_PORT | 8000 | API port |

See the supplied environment example for configuration details.

## Browser demo

Install the demo dependencies:

```bash
pip install -e “.[demo]”
```

Run:

```bash
python demo/app.py
```

The browser interface provides text input, voice selection, speech speed control, and generated audio playback.

## Docker

Build and start Rinvo:

```bash
docker compose up —build
```

The Docker Compose configuration exposes the API on port 8000 and uses a persistent Docker volume for model caching.

The first speech-generation request downloads the model assets if they are not already cached.

## Multilingual support

Rinvo includes language-specific pronunciation handling.

The supported voice prefixes in the current implementation are:

| Prefix | Language |
|—|