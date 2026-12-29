"""Tests for automatic Kokoro model downloading and integrity verification."""

import hashlib

import pytest

from rinvo import models


def test_default_cache_dir():
    assert models.default_cache_dir().name == "rinvo"


def test_sha256(tmp_path):
    file = tmp_path / "sample.bin"
    file.write_bytes(b"rinvo")

    expected = hashlib.sha256(b"rinvo").hexdigest()

    assert models._sha256(file) == expected


def test_fetch_downloads_and_verifies(monkeypatch, tmp_path):
    content = b"verified-model-data"
    name = "kokoro-v1.0.onnx"

    monkeypatch.setitem(
        models.SHA256,
        name,
        hashlib.sha256(content).hexdigest(),
    )

    class FakeResponse:
        def __init__(self):
            self.remaining = content

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self, size=-1):
            result = self.remaining[:size]
            self.remaining = self.remaining[size:]
            return result

    monkeypatch.setattr(
        models.urllib.request,
        "urlopen",
        lambda *args, **kwargs: FakeResponse(),
    )

    result = models.fetch(name, tmp_path)

    assert result.is_file()
    assert result.read_bytes() == b"verified-model-data"


def test_fetch_rejects_checksum_mismatch(monkeypatch, tmp_path):
    name = "kokoro-v1.0.onnx"

    monkeypatch.setitem(models.SHA256, name, "0" * 64)

    class FakeResponse:
        def __init__(self):
            self.sent = False

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self, size=-1):
            if self.sent:
                return b""

            self.sent = True
            return b"incorrect-model-data"

    monkeypatch.setattr(
        models.urllib.request,
        "urlopen",
        lambda *args, **kwargs: FakeResponse(),
    )

    with pytest.raises(RuntimeError, match="Checksum mismatch"):
        models.fetch(name, tmp_path)

    assert not (tmp_path / name).exists()


def test_fetch_kokoro_rejects_invalid_precision(tmp_path):
    with pytest.raises(ValueError, match="precision"):
        models.fetch_kokoro("invalid", tmp_path)


def test_fetch_reuses_verified_cached_file(monkeypatch, tmp_path):
    name = "kokoro-v1.0.onnx"
    content = b"already-downloaded"

    monkeypatch.setitem(
        models.SHA256,
        name,
        hashlib.sha256(content).hexdigest(),
    )

    cached = tmp_path / name
    cached.write_bytes(content)

    def unexpected_download(*args, **kwargs):
        raise AssertionError(
            "A verified cached file should not be downloaded."
        )

    monkeypatch.setattr(
        models.urllib.request,
        "urlopen",
        unexpected_download,
    )

    assert models.fetch(name, tmp_path) == cached