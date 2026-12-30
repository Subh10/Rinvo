# Rinvo v0.6.0 — Model Card

## Model overview

- Project: Rinvo
- Release: v0.6.0
- Backend: Kokoro-82M
- Runtime implementation: Kokoro ONNX
- Model weights included in Rinvo source distribution: No
- Model weights downloaded automatically: Yes, on first synthesis or explicit download
- Model training performed by Rinvo: No
- Default model precision: FP32
- Alternative model precision: INT8

## Model asset management

Rinvo downloads the required Kokoro ONNX model and voice archive automatically when speech synthesis is first requested. Assets are stored in the local Rinvo cache directory and checked against configured SHA-256 checksums before use. Model assets are not bundled in this repository.

The configured upstream asset source and exact filenames are maintained in `src/rinvo/models.py`. The asset hashes pin the expected bytes; they do not independently establish upstream licensing or provenance.

## Language support

The current implementation contains voice-prefix mappings for English, Spanish, French, Hindi, Italian, Japanese, Portuguese, and Chinese. Additional pronunciation dependencies are available through the optional `multi` installation extra.

Actual language availability and pronunciation quality depend on the selected voice, installed dependencies, and upstream model capabilities. Language mapping is not a guarantee of equal quality across languages or voices.

## Runtime and hardware

- Python: 3.11 or 3.12
- Inference runtime: ONNX Runtime
- Execution provider: ONNX Runtime's available provider selection
- Default precision: FP32
- Optional precision: INT8

Hardware-specific performance and compatibility have not yet been independently benchmarked across supported environments. The current runtime does not explicitly enforce the `RINVO_DEVICE` setting.

## Evaluation status

- Automated unit tests: Passed in the release-branch CI matrix for Python 3.11 and 3.12.
- Package build and install smoke test: Passed.
- Real-model end-to-end inference: Passed in GitHub Actions on the release branch.
- Audio artifact: Generated WAV was decoded and checked for non-empty, finite, mono audio at 24 kHz; the workflow uploaded the artifact.
- Independent human listening evaluation: Not recorded.
- Audio quality benchmark: Not recorded.
- Hardware performance benchmark: Not recorded.
- Production deployment validation: Not recorded.

The automated real-inference check demonstrates that the tested runner downloaded the pinned assets and generated structurally valid audio. It does not establish subjective naturalness, pronunciation quality, broad hardware compatibility, or production service readiness.

## Known limitations

- Real inference requires model assets and compatible runtime dependencies.
- First-time model initialization requires internet access to download model assets.
- Multilingual pronunciation may require optional dependencies.
- Voice availability depends on the downloaded voice archive.
- Device selection is automatic; `RINVO_DEVICE` is not explicitly enforced by the runtime.
- No independent quality or latency benchmark is published.
- The API does not include built-in authentication, rate limiting, or tenant isolation.

## Licensing and provenance

Rinvo source code is licensed under Apache License 2.0. The Kokoro implementation, pretrained model weights, voice assets, and third-party dependencies may have separate licensing terms. Their exact upstream revisions and complete licensing review must be confirmed independently before redistribution or commercial deployment.

See [Licensing and Third-Party Provenance](licensing.md).

## Responsible use

Users must have appropriate authorization for any voice assets or recordings they use. Do not use Rinvo to impersonate individuals without authorization. Review applicable privacy, consent, publicity, and legal requirements before deployment.

## Release status

This model card records the implementation and CI validation performed for Rinvo v0.6.0. It is not a certification of model quality, commercial-use permissions, security, or production readiness.
