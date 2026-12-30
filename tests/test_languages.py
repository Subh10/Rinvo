"""Tests for multilingual pronunciation helpers."""

import pytest

from rinvo import languages


@pytest.mark.parametrize(
    "voice, expected",
    [
        ("af_bella", "en"),
        ("bf_emma", "en"),
        ("ef_dora", "es"),
        ("ff_siwis", "fr"),
        ("hf_alpha", "hi"),
        ("if_sara", "it"),
        ("jf_alpha", "ja"),
        ("pf_dora", "pt"),
        ("zf_xiaobei", "zh"),
    ],
)
def test_voice_language_prefixes(voice, expected):
    assert languages.PREFIX[voice[0]] == expected


def test_number_spelling(monkeypatch):
    monkeypatch.setattr(
        "num2words.num2words",
        lambda number, lang: f"number-{number}-{lang}",
    )

    assert languages.spell_numbers("42", "es") == "number-42-es"
    assert languages.spell_numbers("42", "pt") == "number-42-pt_BR"


def test_number_spelling_fallback(monkeypatch):
    def unsupported(number, lang):
        raise NotImplementedError

    monkeypatch.setattr("num2words.num2words", unsupported)

    assert languages.spell_numbers("42", "fr") == "42"


def test_unsupported_number_language():
    with pytest.raises(ValueError, match="Number spelling is unsupported"):
        languages.spell_numbers("42", "zh")


def test_punctuation_normalization():
    text = "नमस्ते，世界。"
    assert text.translate(languages.PUNCT) == "नमस्ते,世界."


def test_affricate_symbol_mapping():
    result = languages.to_model_symbols("t͡ʃ d͡ʒ t͡s d͡z")

    assert "ʧ" in result
    assert "ʤ" in result
    assert "ʦ" in result
    assert "ʣ" in result


def test_g_symbol_normalization():
    assert languages.to_model_symbols("g ɦ") == "ɡ h"


def test_hindi_phonemizer_delegation(monkeypatch):
    monkeypatch.setattr(
        "rinvo.hindi.phonemize",
        lambda text, english: "namaste",
    )

    assert languages.phonemize("नमस्ते", "hi") == "namaste"


def test_unsupported_language_fails():
    with pytest.raises(ValueError, match="Unsupported language"):
        languages.phonemize("hello", "xx")


def test_empty_text_conversion():
    assert languages.to_model_symbols("") == ""