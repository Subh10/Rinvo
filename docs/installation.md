# Installation

## Requirements

- Python 3.11 or 3.12.
- Internet access for the first model-asset download.
- Sufficient disk space for the Kokoro ONNX model and voice archive.

## Install from the repository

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

Install Rinvo:

```bash
python -m pip install .
```

For development and testing:

```bash
python -m pip install ".[dev]"
pytest -q
```

For optional multilingual pronunciation support:

```bash
python -m pip install ".[multi]"
```

For the optional browser demo:

```bash
python -m pip install ".[demo]"
python demo/app.py
```

## Start the API

The default backend is Kokoro. Start the API with:

```bash
rinvo serve
```

Alternatively:

```bash
uvicorn rinvo.api:app --host 127.0.0.1 --port 8000
```

The API documentation is available at `http://127.0.0.1:8000/docs`.

## Model assets

Rinvo automatically downloads the selected Kokoro ONNX model and voice archive when speech synthesis is first requested. Downloads are checked against configured SHA-256 hashes before use.

To download and verify the assets before making a speech request:

```bash
rinvo download
```

The default cache directory is `~/.cache/rinvo`. Set `RINVO_CACHE_DIR` to change it. Set `RINVO_PRECISION=int8` to select the quantized model instead of the default FP32 model.

No manual model-file installation is required.

## Configuration

Copy `.env.example` to `.env` if you want to configure the service using a local environment file. Review the available `RINVO_` settings in the project README.

## Runtime and deployment note

The `/health` endpoint reports process-level health and configured backend information; it does not prove that model initialization or speech generation has succeeded. The current API does not include built-in authentication, rate limiting, or tenant isolation. Add suitable protections before exposing a deployment to untrusted networks.

See [Security and Privacy](security.md) and the [Model Card](model-card.md) for known limitations and validation status.
