# Rinvo v0.6.0 — Model Card

## Model overview

- Project: Rinvo
- Release: v0.6.0
- Candidate backend: Kokoro-82M
- Runtime implementation: Kokoro ONNX
- Model weights included in Rinvo source distribution: No
- Model weights downloaded automatically: Yes
- Model training performed by Rinvo: No
- Default model precision: FP32
- Alternative model precision: INT8

## Model asset management

Rinvo downloads the required model and voice archive automatically when speech synthesis is first requested.

The downloaded assets are stored in the local Rinvo cache directory.

Before accepting downloaded assets, Rinvo checks their SHA-256 checksums against the values configured in its model downloader.

The model assets are not bundled into the Rinvo source repository.

## Language support

The current implementation contains voice-prefix mappings for:

- English
- Spanish
- French
- Hindi
- Italian
- Japanese
- Portuguese
- Chinese

Additional pronunciation dependencies are provided through the optional `multi` installation extra.

Actual language availability and pronunciation quality depend on the selected voice, installed dependencies, and upstream model capabilities.

## Runtime and hardware

- Python: 3.11 or 3.12
- Inference runtime: ONNX Runtime
- Execution providers: CUDA when available, otherwise CPU
- Default precision: FP32
- Optional precision: INT8

Hardware-specific performance and compatibility have not yet been independently benchmarked across supported environments.

## Evaluation status

- Automated unit tests: Implemented.
- Mock-based engine tests: Implemented.
- Model-download checksum tests: Implemented.
- Real-model end-to-end validation: Not yet independently confirmed.
- Audio quality benchmark: Not yet recorded.
- Hardware performance benchmark: Not yet recorded.
- Production deployment validation: Not yet recorded.

Passing mock-based tests does not establish real-model audio quality or production readiness.

## Known limitations

- Real inference requires model assets and compatible runtime dependencies.
- First-time model initialization requires downloading the model assets.
- Multilingual pronunciation requires optional dependencies.
- Voice availability depends on the downloaded voice archive.
- Device selection is currently automatic; the `RINVO_DEVICE` setting is not yet explicitly enforced by the runtime.
- No independent quality or latency benchmark is published in this release documentation.

## Licensing and provenance

Rinvo’s source code is licensed under Apache License 2.0.

The Kokoro implementation, pretrained model weights, voice assets, and third-party dependencies may have separate licensing terms.

The exact upstream revisions and complete model-asset licensing review have not yet been recorded here.

See [Licensing and Third-Party Provenance](licensing.md).

## Responsible use

Users must have appropriate authorization for any voice assets or recordings they use.

Do not use Rinvo to impersonate individuals without authorization. Review applicable privacy, consent, and legal requirements before deployment.

## Release status

This model card describes the intended Rinvo v0.6.0 integration and its current documented implementation status. It does not constitute independent verification of model quality, commercial-use permissions, or production readiness.