"""Download and verify pinned Kokoro-82M ONNX model assets."""

import hashlib
import os
import sys
import tempfile
import urllib.request
from pathlib import Path

RELEASE_URL = (
    "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0"
)

MODEL_FILES = {
    "fp32": "kokoro-v1.0.onnx",
    "int8": "kokoro-v1.0.int8.onnx",
}

VOICES_FILE = "voices-v1.0.bin"

SHA256 = {
    "kokoro-v1.0.onnx": (
        "7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5"
    ),
    "kokoro-v1.0.int8.onnx": (
        "6e742170d309016e5891a994e1ce1559c702a2ccd0075e67ef7157974f6406cb"
    ),
    "voices-v1.0.bin": (
        "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d"
    ),
}


def default_cache_dir() -> Path:
    """Return Rinvo's default model cache directory."""
    return Path.home() / ".cache" / "rinvo"


def _sha256(path: Path) -> str:
    """Calculate a file's SHA-256 digest without loading it all into memory."""
    digest = hashlib.sha256()

    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)

    return digest.hexdigest()


def fetch(name: str, cache_dir: Path) -> Path:
    """Download one supported asset and verify it before installation."""
    if name not in SHA256:
        raise ValueError(f"Unsupported model asset: {name}")

    cache_dir = Path(cache_dir).expanduser()
    target = cache_dir / name
    expected_hash = SHA256[name]

    if target.is_file() and _sha256(target) == expected_hash:
        return target

    cache_dir.mkdir(parents=True, exist_ok=True)

    print(f"Downloading {name}...", file=sys.stderr)

    handle, temp = tempfile.mkstemp(
        dir=cache_dir,
        prefix=f".{name}.",
        suffix=".part",
    )
    os.close(handle)

    part = Path(temp)

    try:
        url = f"{RELEASE_URL}/{name}"

        with urllib.request.urlopen(url, timeout=60) as response:
            with part.open("wb") as output:
                while block := response.read(1 << 20):
                    output.write(block)

        actual_hash = _sha256(part)

        if actual_hash != expected_hash:
            raise RuntimeError(
                f"Checksum mismatch for {name}; refusing to use it."
            )

        part.replace(target)

    finally:
        part.unlink(missing_ok=True)

    return target


def fetch_kokoro(
    precision: str,
    cache_dir: Path,
) -> tuple[Path, Path]:
    """Download the selected model precision and the matching voice archive."""
    if precision not in MODEL_FILES:
        raise ValueError(
            f"precision must be one of {sorted(MODEL_FILES)}"
        )

    model_path = fetch(MODEL_FILES[precision], cache_dir)
    voices_path = fetch(VOICES_FILE, cache_dir)

    return model_path, voices_path