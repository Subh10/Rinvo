"""Pronunciation helpers for non-English Kokoro voices."""

import re
import unicodedata
from functools import lru_cache

from rinvo import hindi

PREFIX = {
    "a": "en", "b": "en", "e": "es", "f": "fr", "h": "hi",
    "i": "it", "j": "ja", "p": "pt", "z": "zh",
}
WORD = re.compile(r"[\w\u0900-\u097F'-]+|[^\w\s\u0900-\u097F'-]+")
PUNCT = str.maketrans({
    "।": ".", "，": ",", "。": ".", "！": "!", "？": "?", "：": ":",
})
VOWELS = "aeiouɛɔ"
NUMBERS = {"es": "es", "fr": "fr", "it": "it", "pt": "pt_BR"}


def spell_numbers(text: str, lang: str) -> str:
    """Convert digit sequences to spoken words for supported languages."""
    from num2words import num2words
    if lang not in NUMBERS:
        raise ValueError(f"Number spelling is unsupported for: {lang}")

    def say(match: re.Match) -> str:
        try:
            return num2words(int(match[0]), lang=NUMBERS[lang])
        except NotImplementedError:
            return match[0]

    return re.sub(r"\d+", say, text)


def add_stress(word: str, ipa: str) -> str:
    """Mark an estimated stressed vowel in Spanish or Italian output."""
    groups = list(re.finditer(r"[aeiouáéíóúàèìòù]+", word.lower()))
    spoken = [i for i, char in enumerate(ipa) if char in VOWELS]
    if not spoken or not groups:
        return ipa

    marked = re.search(r"[áéíóúàèìòù]", word.lower())
    if marked:
        index = len(re.findall(r"[aeiouáéíóúàèìòù]", word.lower()[:marked.start()]))
    else:
        back = 2 if word.lower()[-1] in "aeiouns" else 1
        start = groups[-back].start() if len(groups) >= back else 0
        index = len(re.findall(r"[aeiou]", word.lower()[:start]))

    at = spoken[min(index, len(spoken) - 1)]
    return ipa[:at] + "ˈ" + ipa[at:]


@lru_cache(maxsize=None)
def _engine(lang: str):
    """Initialize and cache the appropriate pronunciation engine."""
    if lang == "zh":
        from misaki import zh
        return zh.ZHG2P()
    if lang == "ja":
        from misaki import ja
        return ja.JAG2P(version="pyopenjtalk")
    if lang == "fr":
        return None
    if lang not in {"es", "it", "pt"}:
        raise ValueError(f"Unsupported language: {lang}")
    import epitran
    return epitran.Epitran({
        "es": "spa-Latn", "it": "ita-Latn", "pt": "por-Latn"
    }[lang])


def _french(text: str) -> str:
    """Convert French text into IPA using Gruut."""
    from gruut import sentences
    output = []
    for sentence in sentences(text, lang="fr-fr"):
        for word in sentence:
            sounds = "".join(word.phonemes or [])
            if sounds in {"|", "‖"} or not any(char.isalnum() for char in word.text):
                output.append(word.text)
            else:
                output.append(sounds)
    return " ".join(part for part in output if part).strip()


def to_model_symbols(ipa: str) -> str:
    """Normalize selected IPA symbols for the Kokoro vocabulary."""
    for old, new in (("t͡s", "ʦ"), ("d͡z", "ʣ"), ("t͡ʃ", "ʧ"), ("d͡ʒ", "ʤ")):
        ipa = ipa.replace(old, new)
    ipa = unicodedata.normalize("NFD", ipa).replace("c\u0327", "ç")
    return ipa.translate(str.maketrans({
        "g": "ɡ", "ɦ": "h", "\u0324": "", "\u0361": "",
    }))


def _extract_phonemes(result, language: str) -> str:
    """Extract a phoneme string from common Misaki G2P return shapes."""
    if isinstance(result, str):
        return result
    if isinstance(result, tuple) and result:
        first = result[0]
        if isinstance(first, str):
            return first
        if isinstance(first, list):
            return " ".join(str(item) for item in first)
    if isinstance(result, list):
        return " ".join(str(item) for item in result)
    raise ValueError(f"Could not extract {language} phonemes from G2P output")


def _misaki(text: str, lang: str) -> str:
    engine = _engine(lang)
    result = engine(text)
    return _extract_phonemes(result, lang)


def _latin_word(word: str, lang: str) -> str:
    if lang == "fr":
        return _french(word)
    engine = _engine(lang)
    if lang in {"es", "it"}:
        ipa = engine.transliterate(word.lower())
        return add_stress(word, ipa)
    return engine.transliterate(word.lower())


def phonemize(text: str, lang: str, english=None) -> str:
    """Convert text into IPA-like symbols supported by the Kokoro vocabulary."""
    if not isinstance(text, str):
        raise TypeError("text must be a string")
    if lang not in set(PREFIX.values()) - {"en"}:
        raise ValueError(f"Unsupported language: {lang}")
    text = text.translate(PUNCT)

    if lang == "hi":
        return to_model_symbols(hindi.phonemize(text, english=english))

    if lang in {"ja", "zh"}:
        return to_model_symbols(_misaki(text, lang))

    if lang in NUMBERS:
        text = spell_numbers(text, lang)

    output = []
    for token in WORD.findall(text):
        if token.isascii() and token.isalpha():
            output.append(_latin_word(token, lang))
        elif token.isspace():
            output.append(token)
        else:
            output.append(token)
    return to_model_symbols(" ".join(part for part in output if part).strip())
