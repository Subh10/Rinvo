"""Play Rinvo speech into Twilio phone calls over a bidirectional Media Stream.

Twilio calls POST /twilio/voice, then opens /twilio/stream. Your agent sends each reply with
POST /twilio/calls/{call_sid}/say and stops it with POST /twilio/calls/{call_sid}/interrupt.
Caller audio is ignored: speech recognition is not part of Rinvo.
"""
import asyncio
import base64
import hashlib
import hmac
import json
import secrets
from urllib.parse import parse_qsl
from xml.sax.saxutils import quoteattr

from fastapi import APIRouter, Header, HTTPException, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import Response
from pydantic import BaseModel

from rinvo.chunking import split_text
from rinvo.config import get_settings
from rinvo.engine import get_engine
from rinvo.telephony import to_mulaw8k

router = APIRouter(prefix="/twilio")
CALLS: dict[str, "Call"] = {}  # in memory: run one server process
FRAME = 1600  # 200 ms of 8 kHz mu-law


def _sign(key: str, data: str) -> str:
    return base64.b64encode(hmac.new(key.encode(), data.encode(), hashlib.sha1).digest()).decode()


def _config():
    settings = get_settings()
    if not (settings.twilio_auth_token and settings.public_url):
        raise HTTPException(503, "Set RINVO_TWILIO_AUTH_TOKEN and RINVO_PUBLIC_URL.")
    return settings


@router.post("/voice")
async def voice(request: Request, x_twilio_signature: str = Header("")) -> Response:
    settings = _config()
    base = settings.public_url.rstrip("/")
    form = dict(parse_qsl((await request.body()).decode(), keep_blank_values=True))
    signed = f"{base}/twilio/voice" + "".join(k + form[k] for k in sorted(form))
    expected = _sign(settings.twilio_auth_token, signed)
    if not secrets.compare_digest(expected.encode(), x_twilio_signature.encode()):
        raise HTTPException(403, "Invalid Twilio signature.")
    url = "wss://" + base.split("://", 1)[-1] + "/twilio/stream"
    token = _sign(settings.twilio_auth_token, form.get("CallSid", ""))
    xml = (
        f"<Response><Connect><Stream url={quoteattr(url)}>"
        f"<Parameter name=\"token\" value={quoteattr(token)}/>"
        "</Stream></Connect></Response>"
    )
    return Response(xml, media_type="application/xml")


class Call:
    def __init__(self, socket: WebSocket, stream_sid: str) -> None:
        self.socket, self.stream_sid = socket, stream_sid
        self.queue: asyncio.Queue = asyncio.Queue(maxsize=100)
        self.generation = 0

    def say(self, text: str) -> None:
        pieces = split_text(text)
        if self.queue.qsize() + len(pieces) > self.queue.maxsize:
            raise HTTPException(429, "Too much speech is already queued.")
        for piece in pieces:
            self.queue.put_nowait((self.generation, piece))

    async def interrupt(self) -> None:
        self.generation += 1
        while not self.queue.empty():
            self.queue.get_nowait()
        await self.socket.send_json({"event": "clear", "streamSid": self.stream_sid})

    async def run(self) -> None:
        settings = get_settings()
        while True:
            born, text = await self.queue.get()
            if born != self.generation:
                continue
            try:
                chunks = get_engine().stream(text, settings.twilio_voice, split=False)
                result = await asyncio.to_thread(next, chunks)
                data = to_mulaw8k(result.audio)
                for at in range(0, len(data), FRAME):
                    if born != self.generation:
                        break
                    payload = base64.b64encode(data[at : at + FRAME]).decode()
                    await self.socket.send_json(
                        {"event": "media", "streamSid": self.stream_sid,
                         "media": {"payload": payload}}
                    )
            except Exception as exc:  # keep the call alive; Twilio accepts no error message
                print(f"Rinvo speech failed: {exc}")


@router.websocket("/stream")
async def stream(socket: WebSocket) -> None:
    settings = get_settings()
    await socket.accept()
    call, call_sid, task = None, "", None
    try:
        while True:
            message = json.loads(await socket.receive_text())
            if message.get("event") == "start" and call is None:
                start = message["start"]
                key = settings.twilio_auth_token
                token = start.get("customParameters", {}).get("token", "")
                sid = start["callSid"]
                if not key or not secrets.compare_digest(_sign(key, sid).encode(), token.encode()):
                    await socket.close(code=1008)
                    return
                call_sid, call = sid, Call(socket, start["streamSid"])
                CALLS[call_sid] = call
                task = asyncio.create_task(call.run())
                if settings.twilio_greeting:
                    call.say(settings.twilio_greeting)
            elif message.get("event") == "stop":
                return
    except (WebSocketDisconnect, ValueError, KeyError):
        pass
    finally:
        if call:
            call.generation += 1
            if CALLS.get(call_sid) is call:
                del CALLS[call_sid]
        if task:
            task.cancel()


class Say(BaseModel):
    text: str


def _find(call_sid: str, authorization: str | None) -> Call:
    key = get_settings().api_key
    if not key:
        raise HTTPException(503, "Set RINVO_API_KEY to control calls.")
    if not secrets.compare_digest((authorization or "").encode(), f"Bearer {key}".encode()):
        raise HTTPException(401, "Missing or invalid bearer token.")
    if call_sid not in CALLS:
        raise HTTPException(404, "No active call with that CallSid.")
    return CALLS[call_sid]


@router.post("/calls/{call_sid}/say", status_code=202)
async def say(call_sid: str, body: Say, authorization: str | None = Header(None)) -> None:
    call = _find(call_sid, authorization)
    if len(body.text) > get_settings().max_text_chars:
        raise HTTPException(413, "Text too long.")
    call.say(body.text)


@router.post("/calls/{call_sid}/interrupt", status_code=202)
async def interrupt(call_sid: str, authorization: str | None = Header(None)) -> None:
    await _find(call_sid, authorization).interrupt()
