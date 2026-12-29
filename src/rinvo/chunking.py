"""Split text so the first audio can be sent before the whole input is synthesized."""

import re

MAX_CHUNK = 300


def _wrap(piece: str) -> list[str]:
    parts = []
    while len(piece) > MAX_CHUNK:
        cut = piece.rfind(" ", 0, MAX_CHUNK)
        cut = cut if cut > 0 else MAX_CHUNK
        parts.append(piece[:cut].strip())
        piece = piece[cut:].strip()
    return [*parts, piece] if piece else parts


def split_text(text: str) -> list[str]:
    """Sentence chunks, with the opening clause split off to reduce time to first audio."""
    pieces = re.split(r"(?<=[.!?;।])\s+|(?<=[。！？])|\n+", text.strip())
    sentences = [s for s in pieces if s.strip()]
    if sentences:
        clause = re.match(r"^(.{30,}?[,:])\s+(.{12,})$", sentences[0], re.DOTALL)
        if clause:
            sentences[0:1] = [clause.group(1), clause.group(2)]
    return [part for sentence in sentences for part in _wrap(sentence.strip())]
