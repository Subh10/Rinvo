"""Rule-based Hindi pronunciation for Rinvo.

Handles Devanagari digits, common Hindi number names, basic orthographic
transliteration, inherent-vowel deletion, nasalization, and embedded English.
"""

import re
import unicodedata

ONES = (
    "शून्य एक दो तीन चार पाँच छह सात आठ नौ दस ग्यारह बारह तेरह चौदह "
    "पंद्रह सोलह सत्रह अठारह उन्नीस बीस इक्कीस बाईस तेईस चौबीस पच्चीस "
    "छब्बीस सत्ताईस अट्ठाईस उनतीस तीस इकतीस बत्तीस तैंतीस चौंतीस पैंतीस "
    "छत्तीस सैंतीस अड़तीस उनतालीस चालीस इकतालीस बयालीस तैंतालीस चवालीस "
    "पैंतालीस छियालीस सैंतालीस अड़तालीस उनचास पचास इक्यावन बावन तिरपन "
    "चौवन पचपन छप्पन सत्तावन अट्ठावन उनसठ साठ इकसठ बासठ तिरसठ चौंसठ "
    "पैंसठ छियासठ सड़सठ अड़सठ उनहत्तर सत्तर इकहत्तर बहत्तर तिहत्तर "
    "चौहत्तर पचहत्तर छिहत्तर सतहत्तर अठहत्तर उनासी अस्सी इक्यासी बयासी "
    "तिरासी चौरासी पचासी छियासी सत्तासी अट्ठासी नवासी नब्बे इक्यानवे "
    "बानवे तिरानवे चौरानवे पचानवे छियानवे सत्तानवे अट्ठानवे निन्यानवे"
).split()

CONSONANTS = {
    "क": "k", "ख": "kʰ", "ग": "ɡ", "घ": "ɡʱ", "ङ": "ŋ",
    "च": "tʃ", "छ": "tʃʰ", "ज": "dʒ", "झ": "dʒʱ", "ञ": "ɲ",
    "ट": "ʈ", "ठ": "ʈʰ", "ड": "ɖ", "ढ": "ɖʱ", "ण": "ɳ",
    "त": "t̪", "थ": "t̪ʰ", "द": "d̪", "ध": "d̪ʱ", "न": "n",
    "प": "p", "फ": "pʰ", "ब": "b", "भ": "bʱ", "म": "m",
    "य": "j", "र": "ɾ", "ल": "l", "व": "ʋ", "श": "ʃ",
    "ष": "ʂ", "स": "s", "ह": "ɦ", "ड़": "ɽ", "ढ़": "ɽʱ",
    "क़": "q", "ख़": "x", "ग़": "ɣ", "ज़": "z", "फ़": "f",
}
VOWELS = {
    "अ": "ə", "आ": "aː", "इ": "ɪ", "ई": "iː", "उ": "ʊ",
    "ऊ": "uː", "ऋ": "ɾɪ", "ए": "eː", "ऐ": "ɛː",
    "ओ": "oː", "औ": "ɔː", "ऑ": "ɔ",
}
MATRAS = {
    "ा": "aː", "ि": "ɪ", "ी": "iː", "ु": "ʊ", "ू": "uː",
    "ृ": "ɾɪ", "े": "eː", "ै": "ɛː", "ो": "oː",
    "ौ": "ɔː", "ॉ": "ɔ",
}
DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")
TOKEN = re.compile(r"[ऀ-ॿ]+|[A-Za-z]+(?:['’-][A-Za-z]+)*|\d+|[^\w\s]+", re.UNICODE)


def number_to_words(number: int) -> str:
    """Spell a non-negative integer using common Indian Hindi number names."""
    if number < 0:
        return "माइनस " + number_to_words(-number)
    if number < 100:
        return ONES[number]
    if number < 1000:
        q, r = divmod(number, 100)
        return ONES[q] + " सौ" + ((" " + number_to_words(r)) if r else "")
    for scale, name in ((10_000_000, "करोड़"), (100_000, "लाख"), (1000, "हज़ार")):
        if number >= scale:
            q, r = divmod(number, scale)
            return number_to_words(q) + " " + name + (
                (" " + number_to_words(r)) if r else ""
            )
    return str(number)


def _transliterate_word(word: str) -> str:
    """Convert a Devanagari word to a practical IPA approximation."""
    word = unicodedata.normalize("NFC", word)
    output = []
    i = 0
    while i < len(word):
        pair = word[i:i + 2]
        if pair in CONSONANTS:
            output.append(CONSONANTS[pair] + "ə")
            i += 2
            continue
        char = word[i]
        if char in CONSONANTS:
            output.append(CONSONANTS[char] + "ə")
        elif char in VOWELS:
            output.append(VOWELS[char])
        elif char in MATRAS:
            if output and output[-1].endswith("ə"):
                output[-1] = output[-1][:-1] + MATRAS[char]
            else:
                output.append(MATRAS[char])
        elif char == "्":
            if output and output[-1].endswith("ə"):
                output[-1] = output[-1][:-1]
        elif char in {"ं", "ँ"}:
            if output:
                output[-1] += "̃"
            else:
                output.append("n")
        elif char == "ः":
            output.append("h")
        elif char in {"़", "‍", "‌"}:
            pass
        else:
            output.append(char)
        i += 1

    ipa = "".join(output)
    # Hindi commonly deletes the final inherent schwa.
    if ipa.endswith("ə"):
        ipa = ipa[:-1]
    # A conservative medial schwa-deletion heuristic; retain short words.
    if len(word) > 4:
        ipa = re.sub(r"ə(?=[kɡŋt̪d̪npbmr lʋsʃɦʈɖ])".replace(" ", ""), "", ipa)
    return ipa


def phonemize(text: str, english=None) -> str:
    """Convert Hindi and embedded English text to model-compatible symbols."""
    if not isinstance(text, str):
        raise TypeError("text must be a string")
    text = text.translate(DIGITS)

    pieces = []
    for token in TOKEN.findall(text):
        if token.isdigit():
            pieces.append(number_to_words(int(token)))
        elif re.fullmatch(r"[ऀ-ॿ]+", token):
            pieces.append(_transliterate_word(token))
        elif re.fullmatch(r"[A-Za-z]+(?:['’-][A-Za-z]+)*", token):
            pieces.append(english(token) if english else token)
        else:
            pieces.append(token)

    return " ".join(piece for piece in pieces if piece).strip()
