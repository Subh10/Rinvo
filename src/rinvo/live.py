"""WebSocket conversation endpoint: text in as it arrives, PCM audio out, with barge-in.

Client sends JSON: {"type": "Speak", "text": "..."}, {"type": "Flush"}, {"type": "Clear"},
{"type": "Close"}. Server sends binary PCM16 frames plus {"type": "Flushed" | "Cleared" | "Error"}.
"""
import asyncio
import json
import re
import secrets

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from rinvo.audio import to_pcm16
from rinvo.config import get_settings
from rinvo.engine import get_engine

router = APIRouter()
SENTENCE_END = re.compile(r"[.!?;:,।](?=\s)|[。！？]|\n")
MIN_PIECE = 12  # shorter fragments sound choppy
MIN_CLAUSE = 30  # a short opening clause runs out before the next piece is ready
MAX_BUFFER = 300
FRAME = 4800 * 2  # 200 ms of 24 kHz PCM16, so Clear takes effect quickly


def take_ready(buffer: str, min_piece: int = MIN_PIECE) -> tuple[list[str], str]:
    """Split off the parts of the buffer that can be spoken now."""
    ready, start = [], 0
    for match in SENTENCE_END.finditer(buffer):
        piece = buffer[start : match.end()].strip()
        need = max(MIN_CLAUSE, min_piece) if match[0] in ",:" else min_piece
        if len(piece) >= need or match[0] in "。！？।\n":
            ready.append(piece)
            start = match.end()
    rest = buffer[start:]
    if len(rest) > MAX_BUFFER:
        cut = rest.rfind(" ", 0, MAX_BUFFER)
        cut = cut if cut > 0 else MAX_BUFFER
        ready.append(rest[:cut].strip())
        rest = rest[cut:]
    return [p for p in ready if p], rest


@router.websocket("/v1/speak")
async def speak(socket: WebSocket, voice: str | None = None, speed: float = 1.0) -> None:
    settings = get_settings()
    expected = f"Bearer {settings.api_key}".encode()
    given = socket.headers.get("authorization", "").encode()
    if settings.api_key and not secrets.compare_digest(given, expected):
        await socket.close(code=1008)
        return
    if not 0.5 <= speed <= 2.0:
        await socket.close(code=1008)
        return
    await socket.accept()
    engine = get_engine()
    queue: asyncio.Queue = asyncio.Queue(maxsize=100)
    generation = 0

    async def sender() -> None:
        while True:
            born, text = await queue.get()
            if born != generation:
                continue
            if text is None:
                await socket.send_json({"type": "Flushed"})
                continue
            try:
                chunks = engine.stream(text, voice, speed, split=False)
                while born == generation:
                    result = await asyncio.to_thread(next, chunks, None)
                    if result is None:
                        break
                    data = to_pcm16(result.audio)
                    for at in range(0, len(data), FRAME):
                        if born != generation:
                            break
                        await socket.send_bytes(data[at : at + FRAME])
            except Exception as exc:  # report and keep the conversation open
                await socket.send_json({"type": "Error", "message": str(exc)})

    task = asyncio.create_task(sender())
    buffer = ""
    try:
        while True:
            try:
                message = json.loads(await socket.receive_text())
                kind = message["type"]
                text = str(message.get("text", ""))
            except (ValueError, KeyError, TypeError, AttributeError):
                await socket.send_json({"type": "Error", "message": "Invalid message"})
                continue
            if kind == "Speak":
                if len(text) > settings.max_text_chars:
                    await socket.send_json({"type": "Error", "message": "Text too long"})
                    continue
                pieces, buffer = take_ready(buffer + text, settings.live_min_chars)
                for piece in pieces:
                    await queue.put((generation, piece))
            elif kind == "Flush":
                if buffer.strip():
                    await queue.put((generation, buffer.strip()))
                buffer = ""
                await queue.put((generation, None))
            elif kind == "Clear":
                generation += 1
                buffer = ""
                while not queue.empty():
                    queue.get_nowait()
                await socket.send_json({"type": "Cleared"})
            elif kind == "Close":
                await socket.close()
                return
    except WebSocketDisconnect:
        pass
    finally:
        generation += 1
        task.cancel()
