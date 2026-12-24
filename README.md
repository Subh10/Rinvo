# Rinvo

**Give your words a voice.** Self-hosted multilingual text-to-speech with a CLI, a streaming REST API and
a GitHub Action. It runs the open [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M) model on CPU.
No API key, account or reference recording is needed.

## GitHub Action

```yaml
- uses: Subh10/Rinvo@v0.6.0
  id: tts
  with:
    text: Hello from Rinvo.
    voice: af_heart
- uses: actions/upload-artifact@v6
  with:
    name: speech
    path: ${{ steps.tts.outputs.audio_path }}
```

The first run downloads about 355 MB of model files and caches them. See [all inputs](docs/github-action.md).

## Command line

Python 3.11 or 3.12.

```bash
pip install git+https://github.com/Subh10/Rinvo@v0.6.0
rinvo say "Welcome to Rinvo." -o hello.wav
rinvo serve
```

## API

```bash
curl http://127.0.0.1:8000/v1/audio/speech -H 'Content-Type: application/json' \
  -d '{"input":"Welcome to Rinvo.","voice":"af_heart","speed":1.0}' --output hello.wav
```

| Field | Values |
| --- | --- |
| `input` | text, up to `RINVO_MAX_TEXT_CHARS` (5000) |
| `response_format` | `wav` (default, complete file) or `pcm` (streamed, 24 kHz, 16-bit mono) |
| `voice` | see `GET /v1/voices` |
| `speed` | 0.5 to 2.0 |

`GET /health` and `GET /v1/models` describe the service. Set `RINVO_API_KEY` to require
`Authorization: Bearer <key>`, and put the server behind HTTPS and rate limiting before exposing it.
Synthesis is serialized per process, so run more processes for concurrent callers.

Docker: `docker compose up --build`. Configuration is listed in [.env.example](.env.example).

## Live conversations

Connect to `ws://127.0.0.1:8000/v1/speak?voice=af_heart` and send JSON as your LLM produces text:
`{"type":"Speak","text":"..."}`, then `{"type":"Flush"}` at the end of a reply. `{"type":"Clear"}`
drops pending speech when the caller interrupts (also stop your own playback buffer), and
`{"type":"Close"}` ends the session. Audio arrives as 24 kHz 16-bit mono PCM. This protocol is
Rinvo's own and is not guaranteed to work with Deepgram clients.

Short phrases that repeat are cached. On a slow CPU, raise `RINVO_LIVE_MIN_CHARS` to trade a later
start for fewer pauses. Try `python benchmarks/conversation.py`. With `onnxruntime-gpu` installed
in place of `onnxruntime`, the GPU is used automatically (untested).

## Phone calls

Rinvo can speak into Twilio calls. See [Twilio setup](docs/twilio.md).

## Languages

Install `rinvo[multi]` for languages other than English (the Action and Docker image include it).
The voice name picks the language; write the text in that language's own script.

| Language | Example voice | Status |
| --- | --- | --- |
| English | `af_heart` | main language |
| Spanish (Latin American), Italian, French | `ef_dora`, `if_sara`, `ff_siwis` | beta |
| Japanese, Mandarin | `jf_alpha`, `zf_xiaobei` | beta |
| Hindi, Portuguese | `hf_alpha`, `pf_dora` | experimental |

For Hindi, `hm_psi` scored best in a speech-recognition check. English words written in Latin
letters inside Hindi text are pronounced as English. French has one voice. Japanese downloads an extra dictionary on first use. The clock-time, phone
number and web address handling is English only. No native speaker has reviewed the output yet.

## Pronunciation

Words missing from the dictionary are spelled out letter by letter. To set how one is said, write it
inline as `[Kubernetes](/kˌubəɹnˈɛTiz/)` using
[Misaki phonemes](https://github.com/hexgrad/misaki/blob/main/EN_PHONES.md), or add it to
`PRONUNCIATIONS` in `src/rinvo/kokoro.py`.

## Latency

On a single CPU core the first streamed audio arrived in about 1.2 to 1.6 seconds. This is not
comparable to GPU-hosted commercial services. See [benchmarks](benchmarks/RESULTS.md).

## Development

```bash
pip install -e '.[dev]'
ruff check .
pytest
RINVO_REAL_MODEL=1 pytest -k real   # downloads the weights
```

## Licensing

Rinvo's code is Apache-2.0. The Kokoro-82M weights are Apache-2.0. Pronunciation uses Misaki without
eSpeak; words missing from its dictionary are spelled out letter by letter. Some dependencies carry
their own obligations, so read [licensing](docs/licensing.md) before redistributing a bundle.

# CI workflows

GitHub Marketplace does not list an action whose repository contains workflow files, so these
live here instead of `.github/workflows/`.

To verify a release, push a copy of this repository to a second (scratch) repository, move both
`.yml` files into `.github/workflows/` there, and confirm they pass.
