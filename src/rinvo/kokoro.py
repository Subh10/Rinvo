"""Run Kokoro-82M with ONNX Runtime and Misaki pronunciation."""

import json
import re
import unicodedata
from dataclasses import replace
from pathlib import Path

import numpy as np

from rinvo import languages

SAMPLE_RATE = 24000
MAX_PHONEMES = 510

PRONUNCIATIONS = {"rinvo": "ɹˈɪnvO"}

CLOCK = re.compile(r"\b([01]?\d|2[0-3]):([0-5]\d)\b")
PHONE = re.compile(r"\b\d{3}(?:-\d{3})?-\d{4}\b")
DOMAIN_DOT = re.compile(
    r"(?<=[A-Za-z0-9])\.(?=(?:com|org|net|io|ai|in|co)\b)"
)

VOCAB = json.loads(
    (Path(__file__).parent / "vocab.json").read_text(encoding="utf-8")
)


def _say_time(match: re.Match) -> str:
    hour, minute = int(match[1]), int(match[2])

    if minute == 0:
        return f"{hour} o'clock" if 0 < hour <= 12 else f"{hour} hundred"

    return f"{hour} oh {minute}" if minute < 10 else f"{hour} {minute}"


def _say_digits(match: re.Match) -> str:
    return ", ".join(" ".join(group) for group in match[0].split("-"))


def normalize(text: str) -> str:
    """Normalize times, phone numbers and web addresses."""
    text = PHONE.sub(
        _say_digits,
        CLOCK.sub(_say_time, text),
    )
    return DOMAIN_DOT.sub(" dot ", text)


def trim_silence(
    audio: np.ndarray,
    margin: int = 1920,
) -> np.ndarray:
    """Remove leading and trailing silence while retaining an 80 ms margin."""
    if margin < 0:
        raise ValueError("margin must not be negative")

    loud = np.flatnonzero(np.abs(audio) > 0.005)

    if not loud.size:
        return audio

    start = max(int(loud[0]) - margin, 0)
    end = min(int(loud[-1]) + margin + 1, len(audio))

    return audio[start:end]


def split_phonemes(phonemes: str) -> list[str]:
    """Split long phoneme strings to fit the model input window."""
    parts = []

    while len(phonemes) > MAX_PHONEMES:
        cut = phonemes.rfind(" ", 0, MAX_PHONEMES)
        cut = cut if cut > 0 else MAX_PHONEMES

        parts.append(phonemes[:cut].strip())
        phonemes = phonemes[cut:].strip()

    return [*parts, phonemes] if phonemes else parts


class Kokoro:
    def __init__(
        self,
        model: Path,
        voices: Path,
    ) -> None:
        import onnxruntime

        available = onnxruntime.get_available_providers()

        providers = [
            provider
            for provider in (
                "CUDAExecutionProvider",
                "CPUExecutionProvider",
            )
            if provider in available
        ]

        if not providers:
            raise RuntimeError(
                "No supported ONNX Runtime execution provider is available."
            )

        self.session = onnxruntime.InferenceSession(
            str(model),
            providers=providers,
        )

        inputs = self.session.get_inputs()
        input_names = {item.name for item in inputs}

        if "input_ids" in input_names:
            self.tokens_input = "input_ids"
        elif "tokens" in input_names:
            self.tokens_input = "tokens"
        else:
            raise RuntimeError(
                "Kokoro model must provide an input_ids or tokens input."
            )

        if not {"style", "speed"}.issubset(input_names):
            raise RuntimeError(
                "Kokoro model is missing its expected style or speed input."
            )

        self.voices = np.load(voices, allow_pickle=False)

        if not hasattr(self.voices, "files"):
            raise RuntimeError(
                "The voice archive is not a valid NumPy voice archive."
            )

        if not self.voices.files:
            raise RuntimeError("The voice archive contains no voices.")

        self._g2p: dict[bool, object] = {}

    def get_voices(self) -> list[str]:
        """Return available voice identifiers."""
        return sorted(self.voices.files)

    def _phonemizer(self, british: bool):
        if british not in self._g2p:
            from misaki import en
            from misaki.en import TokenContext

            g2p = en.G2P(
                trf=False,
                british=british,
                fallback=None,
                unk="",
            )

            def spell(token):
                """Spell unknown words letter by letter."""
                plain = unicodedata.normalize(
                    "NFKD",
                    token.text,
                )

                plain = "".join(
                    char
                    for char in plain
                    if not unicodedata.combining(char)
                )

                known = PRONUNCIATIONS.get(plain.lower())

                if known:
                    return known, 3

                if plain != token.text:
                    retry = g2p.lexicon(
                        replace(token, text=plain, _=token._),
                        TokenContext(),
                    )

                    if retry[0]:
                        return retry

                letters = re.sub(
                    "[^A-Za-z]",
                    "",
                    plain,
                ).upper()

                sounds = [
                    g2p.lexicon.get_NNP(letter)[0]
                    for letter in letters
                ]

                return " ".join(sound for sound in sounds if sound), 1

            g2p.fallback = spell
            self._g2p[british] = g2p

        return self._g2p[british]

    def phonemize(
        self,
        text: str,
        british: bool = False,
    ) -> str:
        """Convert English text into Kokoro-compatible phonemes."""
        return self._phonemizer(british)(
            normalize(text)
        )[0].strip()

    def create(
        self,
        text: str,
        voice: str,
        speed: float = 1.0,
    ) -> np.ndarray:
        """Generate validated mono audio for the selected voice."""
        if not isinstance(text, str) or not text.strip():
            raise ValueError("Text must contain non-whitespace characters.")

        if not voice:
            raise ValueError("A voice identifier is required.")

        if voice not in self.voices.files:
            raise ValueError(f"Unknown Kokoro voice: {voice}")

        if not np.isfinite(speed) or not 0.5 <= speed <= 2.0:
            raise ValueError("Speed must be between 0.5 and 2.0.")

        lang = languages.PREFIX.get(voice[0])

        if lang is None:
            raise ValueError(
                f"Unsupported voice language prefix: {voice[0]}"
            )

        style = self.voices[voice]

        if len(style) == 0:
            raise ValueError(f"Voice '{voice}' contains no style data.")

        phonemes = (
            self.phonemize(text, voice.startswith("b"))
            if lang == "en"
            else languages.phonemize(
                text,
                lang,
                english=self.phonemize,
            )
        )

        audio = []

        for part in split_phonemes(phonemes):
            missing = sorted(set(part) - VOCAB.keys())

            if missing:
                raise ValueError(
                    "Unsupported phoneme symbols: "
                    + ", ".join(repr(char) for char in missing)
                )

            tokens = [VOCAB[char] for char in part]

            if not tokens:
                continue

            style_index = min(len(tokens), len(style)) - 1

            output = self.session.run(
                None,
                {
                    self.tokens_input: np.array(
                        [[0, *tokens, 0]],
                        dtype=np.int64,
                    ),
                    "style": np.asarray(
                        style[style_index],
                        dtype=np.float32,
                    ),
                    "speed": np.array(
                        [speed],
                        dtype=np.float32,
                    ),
                },
            )[0]

            segment = np.asarray(output, dtype=np.float32).ravel()

            if segment.size == 0:
                raise RuntimeError("Kokoro returned an empty audio segment.")

            if not np.isfinite(segment).all():
                raise RuntimeError(
                    "Kokoro returned non-finite audio samples."
                )

            audio.append(segment)

        if not audio:
            raise ValueError("Nothing pronounceable in the text.")

        return trim_silence(np.concatenate(audio))