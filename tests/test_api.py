from types import SimpleNamespace

import numpy as np
from fastapi.testclient import TestClient

from rinvo import api
from rinvo.engine import BackendUnavailableError, SpeechResult


client = TestClient(api.app)


def fake_settings():
    return SimpleNamespace(
        backend="kokoro",
        model_id="kokoro-82m",
        max_text_chars=5000,
    )


class FakeEngine:
    def synthesize(self, text, voice=None, speed=1.0):
        return SpeechResult(
            audio=np.array([0.1, 0.2, 0.3], dtype=np.float32),
            sample_rate=24000,
            model_id="kokoro-82m",
        )


def setup_api(monkeypatch):
    monkeypatch.setattr(api, "get_settings", fake_settings)
    monkeypatch.setattr(api, "get_engine", lambda: FakeEngine())


def test_health(monkeypatch):
    setup_api(monkeypatch)

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert response.json()["backend"] == "kokoro"


def test_models(monkeypatch):
    setup_api(monkeypatch)

    response = client.get("/v1/models")

    assert response.status_code == 200
    assert response.json()["data"][0]["id"] == "kokoro-82m"


def test_speech_returns_wav(monkeypatch):
    setup_api(monkeypatch)

    response = client.post(
        "/v1/audio/speech",
        json={"input": "Hello Rinvo"},
    )

    assert response.status_code == 200
    assert response.headers["content-type"] == "audio/wav"
    assert response.content[:4] == b"RIFF"
    assert response.headers["X-Rinvo-Model"] == "kokoro-82m"


def test_speech_accepts_voice_and_speed(monkeypatch):
    setup_api(monkeypatch)

    response = client.post(
        "/v1/audio/speech",
        json={
            "input": "Hello Rinvo",
            "voice": "af_bella",
            "speed": 1.25,
        },
    )

    assert response.status_code == 200


def test_blank_text_is_rejected(monkeypatch):
    setup_api(monkeypatch)

    response = client.post(
        "/v1/audio/speech",
        json={"input": "   "},
    )

    assert response.status_code == 422


def test_unsupported_format_is_rejected(monkeypatch):
    setup_api(monkeypatch)

    response = client.post(
        "/v1/audio/speech",
        json={
            "input": "Hello",
            "response_format": "mp3",
        },
    )

    assert response.status_code == 422


def test_invalid_speed_is_rejected(monkeypatch):
    setup_api(monkeypatch)

    response = client.post(
        "/v1/audio/speech",
        json={
            "input": "Hello",
            "speed": 3.0,
        },
    )

    assert response.status_code == 422


def test_backend_unavailable_returns_503(monkeypatch):
    setup_api(monkeypatch)

    class UnavailableEngine:
        def synthesize(self, text, voice=None, speed=1.0):
            raise BackendUnavailableError("Kokoro unavailable")

    monkeypatch.setattr(
        api,
        "get_engine",
        lambda: UnavailableEngine(),
    )

    response = client.post(
        "/v1/audio/speech",
        json={"input": "Hello"},
    )

    assert response.status_code == 503
    assert "Kokoro unavailable" in response.json()["detail"]