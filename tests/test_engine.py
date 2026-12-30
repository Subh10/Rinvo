import numpy as np
import pytest

from rinvo.engine import BackendUnavailableError, TTSService


class FakeKokoro:
    def __init__(self, model_path, voices_path):
        self.model_path = model_path
        self.voices_path = voices_path
        self.calls = []

    def get_voices(self):
        return ["af_bella", "af_sarah", "am_adam"]

    def create(self, text, voice, speed):
        self.calls.append((text, voice, speed))
        return np.array([0.1, 0.2, 0.3], dtype=np.float32)


@pytest.fixture
def fake_engine(monkeypatch, tmp_path):
    from rinvo import kokoro, models

    downloaded = tmp_path / "model.onnx"
    voices = tmp_path / "voices.bin"

    downloaded.touch()
    voices.touch()

    monkeypatch.setattr(
        models,
        "fetch_kokoro",
        lambda precision, cache_dir: (downloaded, voices),
    )

    monkeypatch.setattr(kokoro, "Kokoro", FakeKokoro)

    return TTSService(
        backend="kokoro",
        model_id="kokoro-82m",
        precision="fp32",
        cache_dir=tmp_path,
    )


def test_engine_load_is_lazy(fake_engine):
    assert fake_engine._model is None


def test_engine_loads_model_once(fake_engine):
    fake_engine.load()
    first_model = fake_engine._model

    fake_engine.load()

    assert fake_engine._model is first_model


def test_engine_lists_voices(fake_engine):
    assert fake_engine.get_voices() == [
        "af_bella",
        "af_sarah",
        "am_adam",
    ]


def test_synthesize_uses_default_english_voice(fake_engine):
    result = fake_engine.synthesize("Hello Rinvo")

    assert result.model_id == "kokoro-82m"
    assert result.sample_rate == 24000
    assert np.array_equal(
        result.audio,
        np.array([0.1, 0.2, 0.3], dtype=np.float32),
    )

    assert fake_engine._model.calls == [
        ("Hello Rinvo", "af_bella", 1.0)
    ]


def test_synthesize_accepts_custom_voice_and_speed(fake_engine):
    fake_engine.synthesize(
        "Hello again",
        voice="am_adam",
        speed=1.25,
    )

    assert fake_engine._model.calls == [
        ("Hello again", "am_adam", 1.25)
    ]


def test_synthesize_rejects_empty_text(fake_engine):
    with pytest.raises(ValueError, match="non-whitespace"):
        fake_engine.synthesize("   ")


@pytest.mark.parametrize("speed", [0.1, 2.1, 0])
def test_synthesize_rejects_invalid_speed(fake_engine, speed):
    with pytest.raises(ValueError, match="Speed"):
        fake_engine.synthesize("Hello", speed=speed)


def test_synthesize_rejects_unknown_voice(fake_engine):
    with pytest.raises(ValueError, match="Unknown voice"):
        fake_engine.synthesize("Hello", voice="unknown_voice")


def test_mock_backend_is_not_a_speech_engine():
    engine = TTSService(backend="mock")

    with pytest.raises(BackendUnavailableError, match="mock backend"):
        engine.load()


def test_unsupported_backend_is_rejected():
    engine = TTSService(backend="unsupported")

    with pytest.raises(BackendUnavailableError, match="Unsupported backend"):
        engine.load()


def test_invalid_default_voice_fails_during_load(fake_engine):
    fake_engine.default_voice = "not_a_real_voice"

    with pytest.raises(BackendUnavailableError, match="default voice"):
        fake_engine.load()
