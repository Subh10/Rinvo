# Licensing and Third-Party Provenance

## Rinvo source-code license

Rinvo’s original source code is licensed under the **Apache License, Version 2.0**.

See the repository’s [LICENSE](../LICENSE) file.

This license applies to Rinvo’s own source code and does not automatically apply to third-party software, pretrained models, weights, datasets, voice assets, or generated content.

## Kokoro model and assets

Rinvo v0.6.0 uses Kokoro-82M through the Kokoro ONNX implementation.

The model and voice assets are downloaded separately from the upstream distribution. Rinvo verifies downloaded files against configured SHA-256 checksums before accepting them.

Before redistributing model assets or using them commercially, verify and record:

- The exact upstream repository and immutable revision.
- The applicable license for the upstream implementation.
- The separate license and usage terms for pretrained weights.
- The voice archive’s provenance and license.
- Commercial-use and redistribution permissions.
- Required attribution and notice obligations.

Rinvo does not claim to have trained the upstream model.

## Dependencies

Third-party packages may have independent licenses and obligations.

Review the licenses and distribution terms of the dependencies installed through the base package and optional extras, including multilingual and demo dependencies.

## Audio and voice responsibility

- Use only recordings and voice assets you own or have permission to use.
- Do not impersonate individuals without appropriate authorization.
- Do not commit private recordings, credentials, or downloaded model weights.
- Review applicable privacy, consent, and publicity requirements before deployment.

## Release verification checklist

Before making a production or commercial-use claim, verify:

- [ ] Rinvo source-code license is correctly identified as Apache-2.0.
- [ ] Kokoro implementation license is reviewed.
- [ ] Model-weight license and usage restrictions are reviewed.
- [ ] Voice archive provenance and terms are reviewed.
- [ ] Third-party dependency licenses are reviewed.
- [ ] Attribution and redistribution obligations are documented.
- [ ] Any distributed sample audio has appropriate authorization.

## Important distinction

Rinvo’s Apache 2.0 license does not mean that every component downloaded or installed by Rinvo is automatically Apache-licensed or unrestricted for commercial use.

Users are responsible for reviewing the applicable third-party terms before redistribution or deployment.