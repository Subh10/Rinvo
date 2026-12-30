"""Lazy Kokoro TTS engine with automatic, checksum-verified model downloads."""

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np

from rinvo.config import get_settings


SAMPLE_RATE = 24000


class BackendUnavailableError(RuntimeError):
    """Raised when the configured speech backend cannot be loaded or used."""


@dataclass
class SpeechResult:
    audio: np.ndarray
    sample_rate: int
    model_id: str


class TTSService:
    def __init__(
        self,
        backend: str = "kokoro",
        model_id: str = "kokoro-82m",
        device: str = "auto",
        precision: str = "fp32",
        cache_dir: str | Path | None = None,
        default_voice: str | None = None,
    ) -> None:
        self.backend = backend.lower()
        self.model_id = model_id
        self.device = device
        self.precision = precision
        self.cache_dir = Path(cache_dir).expanduser() if cache_dir else None
        self.default_voice = default_voice
        self._model: Any = None

    def load(self) -> None:
        """Load Kokoro once, downloading verified model assets when necessary."""
        if self._model is not None:
            return

        if self.backend == "mock":
            raise BackendUnavailableError(
                "The mock backend does not synthesize speech. "
                "Set RINVO_BACKEND=kokoro to enable speech generation."
            )

        if self.backend != "kokoro":
            raise BackendUnavailableError(
                f"Unsupported backend '{self.backend}'. Supported backend: kokoro."
            )

        try:
            from rinvo.kokoro import Kokoro
            from rinvo.models import default_cache_dir, fetch_kokoro

            cache = self.cache_dir or default_cache_dir()
            model_path, voices_path = fetch_kokoro(self.precision, cache)
            self._model = Kokoro(model_path, voices_path)

            available_voices = self._model.get_voices()
            if not available_voices:
                self._model = None
                raise RuntimeError("The downloaded voice archive contains no voices.")

            if self.default_voice and self.default_voice not in available_voices:
                self._model = None
                raise RuntimeError(
                    f"Configured default voice '{self.default_voice}' is unavailable."
                )

        except Exception as exc:
            self._model = None
            if isinstance(exc, BackendUnavailableError):
                raise
            raise BackendUnavailableError(
                f"Could not initialize Kokoro: {exc}"
            ) from exc

    def get_voices(self) -> list[str]:
        """Return available voice identifiers."""
        self.load()
        return self._model.get_voices()

    def synthesize(
        self,
        text: str,
        voice: str | None = None,
        speed: float = 1.0,
    ) -> SpeechResult:
        if not isinstance(text, str) or not text.strip():
            raise ValueError("Text must contain non-whitespace characters.")

        if not np.isfinite(speed) or not 0.5 <= speed <= 2.0:
            raise ValueError("Speed must be between 0.5 and 2.0.")

        self.load()

        available_voices = self._model.get_voices()

        selected_voice = voice or self.default_voice
        if selected_voice is None:
            # Prefer a deterministic English voice when none is configured.
            selected_voice = next(
                (name for name in available_voices if name.startswith(("a", "b"))),
                available_voices[0],
            )

        if selected_voice not in available_voices:
            raise ValueError(
                f"Unknown voice '{selected_voice}'. "
                f"Available voices include: {', '.join(available_voices[:12])}."
            )

        try:
            generated = self._model.create(
                text.strip(),
                selected_voice,
                speed,
            )
            audio = np.asarray(generated, dtype=np.float32).squeeze()

            if audio.ndim != 1:
                raise ValueError("Expected mono audio from Kokoro.")

            if audio.size == 0:
                raise ValueError("Kokoro returned empty audio.")

            if not np.isfinite(audio).all():
                raise ValueError("Kokoro returned non-finite audio samples.")

            return SpeechResult(
                audio=audio,
                sample_rate=SAMPLE_RATE,
                model_id=self.model_id,
            )

        except BackendUnavailableError:
            raise
        except Exception as exc:
            raise BackendUnavailableError(
                f"Kokoro speech generation failed: {exc}"
            ) from exc


@lru_cache(maxsize=1)
def get_engine() -> TTSService:
    """Return the process-wide lazy TTS service."""
    settings = get_settings()

    return TTSService(
        backend=settings.backend,
        model_id=settings.model_id,
        device=settings.device,
        precision=getattr(settings, "precision", "fp32"),
        cache_dir=getattr(settings, "cache_dir", None),
        default_voice=getattr(settings, "default_voice", None),
    )