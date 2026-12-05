"""Thin forwarder for the main server: /api/voice/* -> the voice service (docs/voice/VOICE.md 5.1, 5.7, 5.9).

The integrator adds two lines to api.py (the voice role never edits it):

    from hemy.voice_api import router as voice_router   # thin forwarder to 127.0.0.1:8010, no models, httpx only
    app.include_router(voice_router)                    # /api/voice/*: api_guard keeps the origin rule

- No model and no import from `hemy`: FastAPI and httpx only, so the main server starts and runs exactly as before.
- The main server's api_guard checks the Origin header first (403 cross_origin) and exempts /api/voice/ from its
  JSON-only rule. The Origin header is not forwarded: the voice service checks it again only for direct calls.
- Uploads stay in RAM: the body is read from request.stream() and the read stops at 1 MB (413 too_long; 5 Dec: a
  turn may last 30 s, 960 KB of WAV; was 512 KB). The multipart body is never parsed here; its bytes go to the
  voice service unchanged.
- Timeouts: listen 25 s (5 Dec, was 20 s), reply 15 s, tts 10 s, health and end 2 s. A refused connection or a
  timeout gives 503 voice_offline, and the kiosk then works by touch.
HEMY_VOICE_URL (default http://127.0.0.1:8010) says where the voice service listens.
"""
from __future__ import annotations

import os

import httpx
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse, Response

router = APIRouter()
MAX_BODY = 1024 * 1024
TIMEOUTS = {"listen": 25.0, "reply": 15.0, "tts": 10.0, "health": 2.0, "end": 2.0}
_PASS_HEADERS = ("content-type", "cache-control", "x-hemy-tts-cache")


def voice_url() -> str:
    return (os.environ.get("HEMY_VOICE_URL") or "http://127.0.0.1:8010").rstrip("/")


def _error(code: str, message: str, status: int, **extra) -> JSONResponse:
    return JSONResponse({**extra, "error": code, "message": message}, status_code=status,
                        headers={"Cache-Control": "no-store"})


async def _body(request: Request) -> bytes | None:
    """The body, at most MAX_BODY bytes; None when it is larger (the caller answers 413)."""
    cl = request.headers.get("content-length")
    if cl and cl.strip().isdigit() and int(cl) > MAX_BODY:
        return None
    buf = bytearray()
    async for chunk in request.stream():
        buf += chunk
        if len(buf) > MAX_BODY:
            return None
    return bytes(buf)


async def _forward(request: Request, name: str) -> Response:
    content = b""
    headers = {}
    if request.method == "POST":
        body = await _body(request)
        if body is None:
            return _error("too_long", "At most 1024 KB per request.", 413)
        content = body
        if request.headers.get("content-type"):
            headers["content-type"] = request.headers["content-type"]
    try:
        async with httpx.AsyncClient(timeout=TIMEOUTS[name]) as c:
            r = await c.request(request.method, f"{voice_url()}/api/voice/{name}", content=content or None,
                                headers=headers)
    except httpx.HTTPError:
        extra = {"ok": False} if name == "health" else {}
        return _error("voice_offline", "The voice service is not running; use the touch screen.", 503, **extra)
    out = {k: v for k, v in r.headers.items() if k.lower() in _PASS_HEADERS}
    out.setdefault("cache-control", "no-store")
    return Response(content=r.content, status_code=r.status_code, headers=out)


@router.post("/api/voice/listen")
async def voice_listen(request: Request) -> Response:
    return await _forward(request, "listen")


@router.post("/api/voice/reply")
async def voice_reply(request: Request) -> Response:
    return await _forward(request, "reply")


@router.post("/api/voice/tts")
async def voice_tts(request: Request) -> Response:
    return await _forward(request, "tts")


@router.post("/api/voice/end")
async def voice_end(request: Request) -> Response:
    return await _forward(request, "end")


@router.get("/api/voice/health")
async def voice_health(request: Request) -> Response:
    return await _forward(request, "health")
