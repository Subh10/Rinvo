# Rinvo v0.6.0

**Give your words a voice.**

Rinvo is an open-source, self-hostable AI voice-generation and text-to-speech platform powered by Kokoro-82M. It transforms written text into natural-sounding speech through an integrated voice-generation engine, developer API, command-line interface, and optional interactive web demo.

Built for developers, creators, and organizations, Rinvo makes AI-powered speech generation accessible, extensible, and self-hostable. provides a Python interface, REST API, command-line interface, and optional browser demo. Model assets are downloaded automatically on first use and verified using SHA-256 checksums.

## Features

- Kokoro-82M speech synthesis through ONNX Runtime.
- Automatic first-use model and voice downloads.
- SHA-256 verification of downloaded model assets.
- FastAPI REST API with WAV output.
- Command-line interface.
- Optional Gradio browser demo.
- Configurable voices and speech speed.
- Lazy model initialization and persistent local model cache.
- Optional pronunciation support for English, Spanish, French, Hindi, Italian, Japanese, Portuguese, and Chinese, subject to voice and dependency availability.

## Requirements

- Python 3.11 or 3.12.
- Internet access for the first model download.
- Sufficient disk space for model assets.
- CPU, or a compatible ONNX Runtime execution provider.

## Installation

Clone the repository and enter its directory:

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

Install Rinvo:

```bash
python -m pip install .
```

For development and testing:

```bash
python -m pip install ".[dev]"
```

For additional multilingual pronunciation dependencies:

```bash
python -m pip install ".[multi]"
```

For the optional browser demo:

```bash
python -m pip install ".[demo]"
```

To install all optional components:

```bash
python -m pip install ".[dev,multi,demo]"
```

## Model downloads

Rinvo downloads the required Kokoro ONNX model and voice archive automatically when speech synthesis is first requested.

The default model precision is FP32. Set `RINVO_PRECISION=int8` to use the quantized model.

Downloaded assets are checked against their configured SHA-256 checksums before they are accepted. The default cache directory is:

```text
~/.cache/rinvo
```

Set `RINVO_CACHE_DIR` to change the cache location.

To download and verify model assets before generating speech:

```bash
rinvo download
```

Manual model-file installation is not required. The first download requires internet access.

## Quick start

Start the API:

```bash
rinvo serve
```

By default, the API listens on `http://127.0.0.1:8000`.

Interactive API documentation:

```text
http://127.0.0.1:8000/docs
```

Health endpoint:

```text
http://127.0.0.1:8000/health
```

Generate speech using the API:

```bash
curl -X POST "http://127.0.0.1:8000/v1/audio/speech" \
  -H "Content-Type: application/json" \
  -d '{"input":"Welcome to Rinvo.","response_format":"wav"}' \
  --output rinvo.wav
```

Successful requests return WAV audio.

## Command-line interface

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
rinvo say "Welcome to Rinvo." -o welcome.wav
```

Choose a voice and speech speed:

```bash
rinvo say "Hello there." --voice af_bella --speed 1.0 -o hello.wav
```

Start the API:

```bash
rinvo serve
```

## API reference

### POST /v1/audio/speech

Request:

```json
{
  "input": "Welcome to Rinvo.",
  "response_format": "wav",
  "voice": "af_bella",
  "speed": 1.0
}
```

- `input`: text to synthesize.
- `response_format`: currently supports `wav`.
- `voice`: optional Kokoro voice identifier. If omitted, Rinvo selects an available English voice where possible.
- `speed`: speech speed from 0.5 to 2.0.

Successful responses use the `audio/wav` media type.

### GET /health

Returns process-level service health and configured backend information. It does not guarantee that model initialization or speech generation has succeeded.

### GET /v1/models

Returns the configured model and backend identifiers.

## Configuration

Rinvo reads environment variables with the `RINVO_` prefix. A sample configuration is provided in `.env.example`.

| Variable | Default | Purpose |
|---|---|---|
| `RINVO_BACKEND` | `kokoro` | Speech backend |
| `RINVO_MODEL_ID` | `kokoro-82m` | Model identifier |
| `RINVO_DEVICE` | `auto` | Device preference setting |
| `RINVO_PRECISION` | `fp32` | Model precision: `fp32` or `int8` |
| `RINVO_CACHE_DIR` | `~/.cache/rinvo` | Model cache directory |
| `RINVO_DEFAULT_VOICE` | unset | Optional default voice |
| `RINVO_MAX_TEXT_CHARS` | `5000` | Maximum input length |
| `RINVO_HOST` | `127.0.0.1` | API bind address |
| `RINVO_PORT` | `8000` | API port |

Note: the current runtime does not explicitly enforce `RINVO_DEVICE`; see the model card for documented limitations.

## Browser demo

Install the demo dependencies:

```bash
python -m pip install ".[demo]"
```

Run the browser demo from the repository root:

```bash
python demo/app.py
```

## Docker

Build and start Rinvo:

```bash
docker compose up --build
```

The Compose configuration exposes the API on port 8000 and uses a persistent Docker volume for model caching. Model assets are downloaded on the first speech-generation request if they are not already cached.

## Multilingual support

The current pronunciation implementation maps Kokoro voice prefixes as follows:

| Prefix | Language |
|---|---|
| `a`, `b` | English |
| `e` | Spanish |
| `f` | French |
| `h` | Hindi |
| `i` | Italian |
| `j` | Japanese |
| `p` | Portuguese |
| `z` | Chinese |

Install the `multi` extra for additional pronunciation dependencies. Actual voice availability and pronunciation quality depend on the selected voice, installed dependencies, and upstream model capabilities.

## GitHub Action

The official GitHub Marketplace Action is maintained in the separate [Rinvo-action repository](https://github.com/Subh10/Rinvo-action). It sends text to an already-running Rinvo API and saves the returned WAV file; it does not deploy or host a TTS server. See [GitHub Action and Marketplace instructions](docs/github-action.md) for setup, inputs, security requirements, and release status.

## Security and licensing

The current API does not provide built-in authentication, rate limiting, or tenant isolation. Do not expose it directly to an untrusted network without appropriate gateway or reverse-proxy protections.

Rinvo source code is licensed under Apache-2.0. The upstream model, voice assets, and third-party dependencies may have separate terms. Review those terms before redistribution or commercial deployment.

See [Security and Privacy](docs/security.md), [Model Card](docs/model-card.md), and [Licensing and Third-Party Provenance](docs/licensing.md).

## Project status

Rinvo v0.6.0 includes the Kokoro ONNX integration, API, CLI, automatic checksum-verified model downloads, and automated tests. A passing unit-test suite does not by itself establish real-model audio quality, hardware performance, or production deployment readiness. Those require validation against a real model-backed deployment.

