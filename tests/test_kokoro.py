"""Tests for the Kokoro ONNX inference wrapper."""

import sys
from types import SimpleNamespace

import numpy as np
import pytest

from rinvo import kokoro


class FakeSession:
    def __init__(self, input_name="tokens"):
        self.calls = []
        self.input_name = input_name

    def get_inputs(self):
        return [
            SimpleNamespace(name=self.input_name),
            SimpleNamespace(name="style"),
            SimpleNamespace(name="speed"),
        ]

    def run(self, outputs, inputs):
        self.calls.append(inputs)
        return [np.array([[0.1, 0.2, 0.3]], dtype=np.float32)]


class FakeVoices:
    def __init__(self):
        self.files = ["af_bella", "am_adam"]

    def __getitem__(self, key):
        return np.ones((510, 2), dtype=np.float32)


@pytest.fixture
def fake_kokoro(monkeypatch, tmp_path):
    session = FakeSession()
    fake_onnxruntime = SimpleNamespace(
        get_available_providers=lambda: ["CPUExecutionProvider"],
        InferenceSession=lambda *args, **kwargs: session,
    )
    monkeypatch.setitem(sys.modules, "onnxruntime", fake_onnxruntime)
    monkeypatch.setattr(kokoro.np, "load", lambda path, **kwargs: FakeVoices())

    model = kokoro.Kokoro(tmp_path / "model.onnx", tmp_path / "voices.bin")
    return model, session


def test_voice_list(fake_kokoro):
    model, _ = fake_kokoro
    assert model.get_voices() == ["af_bella", "am_adam"]


def test_english_synthesis(fake_kokoro, monkeypatch):
    model, session = fake_kokoro
    symbol = next(iter(kokoro.VOCAB))
    monkeypatch.setattr(model, "phonemize", lambda text, british=False: symbol)

    audio = model.create("Hello", "af_bella")

    assert audio.ndim == 1
    assert audio.size > 0
    assert len(session.calls) == 1
    assert session.calls[0]["speed"][0] == 1.0


def test_custom_speed_is_passed_to_model(fake_kokoro, monkeypatch):
    model, session = fake_kokoro
    symbol = next(iter(kokoro.VOCAB))
    monkeypatch.setattr(model, "phonemize", lambda text, british=False: symbol)

    model.create("Hello", "af_bella", speed=1.25)

    assert session.calls[0]["speed"][0] == pytest.approx(1.25)


@pytest.mark.parametrize("input_name", ["tokens", "input_ids"])
def test_supported_onnx_input_names(monkeypatch, tmp_path, input_name):
    session = FakeSession(input_name=input_name)
    fake_onnxruntime = SimpleNamespace(
        get_available_providers=lambda: ["CPUExecutionProvider"],
        InferenceSession=lambda *args, **kwargs: session,
    )
    monkeypatch.setitem(sys.modules, "onnxruntime", fake_onnxruntime)
    monkeypatch.setattr(kokoro.np, "load", lambda path, **kwargs: FakeVoices())

    model = kokoro.Kokoro(tmp_path / "model.onnx", tmp_path / "voices.bin")
    symbol = next(iter(kokoro.VOCAB))
    monkeypatch.setattr(model, "phonemize", lambda text, british=False: symbol)

    model.create("Hello", "af_bella")

    assert model.tokens_input == input_name
    assert input_name in session.calls[0]
    assert "style" in session.calls[0]
    assert "speed" in session.calls[0]


def test_missing_token_input_is_rejected(monkeypatch, tmp_path):
    session = FakeSession(input_name="text")
    fake_onnxruntime = SimpleNamespace(
        get_available_providers=lambda: ["CPUExecutionProvider"],
        InferenceSession=lambda *args, **kwargs: session,
    )
    monkeypatch.setitem(sys.modules, "onnxruntime", fake_onnxruntime)

    with pytest.raises(RuntimeError, match="input_ids or tokens"):
        kokoro.Kokoro(tmp_path / "model.onnx", tmp_path / "voices.bin")


def test_missing_style_input_is_rejected(monkeypatch, tmp_path):
    session = FakeSession()
    session.get_inputs = lambda: [SimpleNamespace(name="tokens"), SimpleNamespace(name="speed")]
    fake_onnxruntime = SimpleNamespace(
        get_available_providers=lambda: ["CPUExecutionProvider"],
        InferenceSession=lambda *args, **kwargs: session,
    )
    monkeypatch.setitem(sys.modules, "onnxruntime", fake_onnxruntime)

    with pytest.raises(RuntimeError, match="style or speed"):
        kokoro.Kokoro(tmp_path / "model.onnx", tmp_path / "voices.bin")


def test_unknown_voice_is_rejected(fake_kokoro):
    model, _ = fake_kokoro
    with pytest.raises(ValueError, match="Unknown Kokoro voice"):
        model.create("Hello", "not-a-voice")


def test_invalid_speed_is_rejected(fake_kokoro):
    model, _ = fake_kokoro
    with pytest.raises(ValueError, match="Speed must be between"):
        model.create("Hello", "af_bella", speed=3.0)


def test_empty_text_is_rejected(fake_kokoro):
    model, _ = fake_kokoro
    with pytest.raises(ValueError, match="Text must contain"):
        model.create("   ", "af_bella")


def test_split_phonemes_respects_window():
    text = "a" * 1100
    chunks = kokoro.split_phonemes(text)
    assert "".join(chunks) == text
    assert all(len(chunk) <= kokoro.MAX_PHONEMES for chunk in chunks)


def test_trim_silence_keeps_margin():
    audio = np.zeros(10000, dtype=np.float32)
    audio[4000:5000] = 0.1
    trimmed = kokoro.trim_silence(audio, margin=100)
    assert len(trimmed) == 1200
