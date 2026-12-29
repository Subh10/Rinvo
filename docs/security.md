# Security and Privacy

## Security principles

Rinvo is designed for local and self-hosted text-to-speech deployments. Operators are responsible for securing the environment in which the application runs.

## Credentials and sensitive files

- Never commit API keys, credentials, access tokens, or private recordings.
- Do not commit downloaded model weights or voice archives.
- Keep environment files containing secrets outside version control.
- Restrict access to model caches and generated audio files.
- Use appropriate filesystem permissions for application data.

## Input handling

- Treat submitted text and uploaded audio as untrusted input.
- Enforce input-length limits.
- Validate request parameters and supported output formats.
- Avoid logging complete user text or sensitive request content.
- Review upstream model and dependency security advisories regularly.

## API deployment security

The current API does not provide built-in authentication or comprehensive abuse protection.

Before exposing Rinvo to an untrusted network, operators should implement:

- Authentication and authorization.
- HTTPS through a properly configured reverse proxy or gateway.
- Rate limiting and request quotas.
- Request-size and input-length limits.
- Concurrency limits and queue management.
- Request and inference timeouts.
- Resource monitoring and operational alerting.
- Appropriate network and firewall restrictions.

Do not assume that running the API or Docker container makes a deployment internet-ready.

## Model and voice assets

- Model assets are downloaded from the configured upstream distribution.
- SHA-256 verification is performed before downloaded assets are accepted.
- Use only voice recordings and reference audio that you own or are authorized to use.
- Do not use voice synthesis to impersonate individuals without appropriate authorization.
- Review applicable consent, privacy, publicity, and intellectual-property requirements.

## Privacy and data retention

Rinvo operators should document:

- Whether request text is logged.
- Whether generated audio is retained.
- Where model assets and application caches are stored.
- Who can access generated audio and application logs.
- How temporary files are cleaned up.
- Applicable retention and deletion policies.

Avoid retaining user input or generated audio unless necessary and clearly disclosed.

Local installations, Docker deployments, and hosted demonstrations may have different logging and retention behavior. Document the actual configuration of each deployment.

## Operational security

Operators should:

- Keep Python, ONNX Runtime, and other dependencies updated.
- Use trusted package sources.
- Review dependency vulnerabilities before production deployment.
- Run the service with the minimum permissions required.
- Back up configuration and operational data securely.
- Monitor resource consumption and unexpected inference activity.

## Current security limitations

The following capabilities should not be assumed to exist in Rinvo v0.6.0:

- Built-in API authentication.
- Built-in API rate limiting.
- Built-in tenant isolation.
- Built-in request concurrency management.
- Centralized audit logging.
- Enterprise identity integration.

These controls require additional implementation or deployment-level infrastructure.

## Responsible use

Rinvo is a speech-generation toolkit. Operators and users are responsible for ensuring that their use complies with applicable laws, consent requirements, and third-party licensing terms.

Report security vulnerabilities privately to the repository maintainers rather than publishing exploitable details.