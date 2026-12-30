"""Command line interface: rinvo say | download | voices | serve."""

import argparse
from pathlib import Path

from rinvo.audio import to_wav_bytes
from rinvo.config import get_settings
from rinvo.engine import get_engine


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        prog="rinvo",
        description="Local text-to-speech",
    )
    commands = parser.add_subparsers(dest="command", required=True)

    say = commands.add_parser("say", help="Write speech to a WAV file")
    say.add_argument("text")
    say.add_argument("-o", "--output", default="rinvo.wav")
    say.add_argument("--voice")
    say.add_argument("--speed", type=float, default=1.0)

    commands.add_parser("download", help="Download and verify model weights")
    commands.add_parser("voices", help="List available Kokoro voices")
    commands.add_parser("serve", help="Run the HTTP API")

    args = parser.parse_args(argv)

    if args.command == "serve":
        import uvicorn

        settings = get_settings()
        uvicorn.run(
            "rinvo.api:app",
            host=settings.host,
            port=settings.port,
        )

    elif args.command == "download":
        get_engine().load()
        print("Kokoro model and voices are ready.")

    elif args.command == "voices":
        for voice in get_engine().get_voices():
            print(voice)

    elif args.command == "say":
        if not 0.5 <= args.speed <= 2.0:
            parser.error("--speed must be between 0.5 and 2.0")

        result = get_engine().synthesize(
            args.text,
            voice=args.voice,
            speed=args.speed,
        )

        path = Path(args.output)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(to_wav_bytes(result.audio, result.sample_rate))

        print(f"Wrote {path}")


if __name__ == "__main__":
    main()