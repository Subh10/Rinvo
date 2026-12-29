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

    monkeypatch.setattr(
        kokoro.np,
        "load",
        lambda path, **kwargs: FakeVoices(),
    )

    model = kokoro.Kokoro(
        tmp_path / "model.onnx",
        tmp_path / "voices.bin",
    )

    return model, session


def test_voice_list(fake_kokoro):
    model, _ = fake_kokoro

    assert model.get_voices() == ["af_bella", "am_adam"]


def test_english_synthesis(fake_kokoro, monkeypatch):
    model, session = fake_kokoro
    symbol = next(iter(kokoro.VOCAB))

    monkeypatch.setattr(
        model,
        "phonemize",
        lambda text, british=False: symbol,
    )

    audio = model.create("Hello", "af_bella")

    assert audio.ndim == 1
    assert audio.size > 0
    assert len(session.calls) == 1
    assert session.calls[0]["speed"][0] == 1.0


def test_custom_speed_is_passed_to_model(fake_kokoro, monkeypatch):
    model, session = fake_kokoro
    symbol = next(iter(kokoro.VOCAB))

    monkeypatch.setattr(
        model,
        "phonemize",
        lambda text, british=False: symbol,
    )

    model.create("Hello", "af_bella", speed=1.25)

    assert session.calls[0]["speed"][0] == pytest.approx(1.25)


@pytest.mark.parametrize("input_name", ["tokens", "input_ids"])
def test_supported_onnx_input_names(monkeypatch, tmp_path, input_name):
    session = FakeSession(input_name=input_name)

    fake_onnxruntime = SimpleNamespace(
        get_available_pro