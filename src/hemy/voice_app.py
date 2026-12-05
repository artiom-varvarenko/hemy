"""Hemy voice service: the process that holds the speech models (docs/voice/VOICE.md 5).

    cd src && OMP_WAIT_POLICY=PASSIVE ../.venv/bin/uvicorn hemy.voice_app:app --host 127.0.0.1 --port 8010
    (src/tools/voice/run_voice.sh does this with the memory guard and choom; HEMY_VOICE_DEV=1 also serves src/web
    at /static, so /static/voice/ works on this port without the main server.)

Routes (5.2-5.7): POST /api/voice/listen (multipart: audio, session, ui_lang, ui_source), POST /api/voice/reply,
POST /api/voice/tts, GET /api/voice/health, POST /api/voice/end. Errors are {"error": code, "message": text}.

The main server never imports this module: it includes `hemy.voice_api.router`, which forwards /api/voice/* here.
Uploads stay in RAM: the body is read from the stream with a 1 MB cap (5 Dec: a turn may last 30 s; was 512 KB and
12 s) and the multipart parts are parsed from those bytes (no SpooledTemporaryFile, no file). Only one turn holds Whisper at a time; a second waits up to 6 s and
then gets 429 busy.
"""
from __future__ import annotations

import asyncio
import json
import logging
import re
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Request
from fastapi.responses import JSONResponse, RedirectResponse, Response
from python_multipart.multipart import MultipartParser, parse_options_header

from hemy.voice import strings
from hemy.voice.asr import EngineError, EngineHost
from hemy.voice.audio import AudioError
from hemy.voice.decide import SUPPORTED, UI_SOURCES, rule_settings
from hemy.voice.eleven import LANG_RE, ElevenTTS, NoVoice, Speech, spoken_lang
from hemy.voice.lid import ApertusJudge, BusyError, Listener, SessionStore, TextLID
from hemy.voice.reply import Replier
from hemy.voice.settings import TEXTLID_ID, VAD_ID, VOICES, WEB, WHISPER_ID, VoiceSettings, mem_available_mb
from hemy.voice.tts import MAX_CHARS, TTS, TTSError
from hemy.voice.vad import VAD

log = logging.getLogger("hemy.voice")
SESSION_RE = re.compile(r"^[A-Za-z0-9_-]{16,64}$")
RESPONSE_KEYS = ("lang", "lang_name", "confidence", "dialect", "alternatives", "decision", "reply_lang",
                 "transcript", "ms", "speech_ms", "reason", "buttons", "offer", "heard", "locked", "turn", "engine")


class VoiceHTTPError(Exception):
    def __init__(self, code: str, message: str, status: int):
        super().__init__(message)
        self.code, self.message, self.status = code, message, status


def _err(code: str, message: str, status: int, **extra) -> JSONResponse:
    return JSONResponse({**extra, "error": code, "message": message}, status_code=status,
                        headers={"Cache-Control": "no-store"})


class VoiceService:
    """Everything one process holds: settings, the engine host, VAD, sessions, judge, text LID, TTS, replies."""

    def __init__(self, settings: VoiceSettings, transport=None):
        self.s = settings
        self.host = EngineHost(settings)
        self.vad = VAD(settings.vad_path)
        self.sessions = SessionStore(settings.session_ttl_s, settings.max_sessions)
        self.judge = ApertusJudge(settings.llm_base_url, settings.llm_name, settings.llm_api_key,
                                  live=settings.mode == "live" and settings.judge, transport=transport)
        self.textlid = TextLID(settings.glotlid_path, settings.textlid)
        self.listener = Listener(settings, self.host, self.vad, self.sessions, self.judge, self.textlid)
        self.tts = TTS(settings.piper_url, transport=transport, voice_dir=settings.piper_dir)
        self.eleven = ElevenTTS(settings, transport=transport)     # 5 Dec: the stage's second engine
        self.speech = Speech(self.tts, self.eleven)
        self.replier = Replier(settings, transport=transport)

    @property
    def offline(self) -> bool:
        """Replay mode loads no model (VOICE.md 5.5); the fake engine still runs for tests."""
        return self.s.mode == "replay" and self.host.name != "fake"


def _configure_logging() -> None:
    lg = logging.getLogger("hemy.voice")
    if not lg.handlers:
        h = logging.StreamHandler()
        h.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
        lg.addHandler(h)
    lg.setLevel(logging.INFO)


async def _read_body(request: Request, cap: int) -> bytes:
    """The request body, from the stream, never more than `cap` bytes (413 too_long otherwise)."""
    cl = request.headers.get("content-length")
    if cl and cl.strip().isdigit() and int(cl) > cap:
        raise VoiceHTTPError("too_long", f"At most {cap // 1024} KB per request.", 413)
    buf = bytearray()
    async for chunk in request.stream():
        buf += chunk
        if len(buf) > cap:
            raise VoiceHTTPError("too_long", f"At most {cap // 1024} KB per request.", 413)
    return bytes(buf)


def parse_multipart(body: bytes, content_type: str, max_parts: int = 8) -> dict[str, bytes]:
    """multipart/form-data from bytes in RAM -> {field name: raw bytes}. No temporary file is ever created."""
    _, params = parse_options_header(content_type)
    boundary = params.get(b"boundary")
    if not boundary:
        raise VoiceHTTPError("bad_field", "multipart body without a boundary", 400)
    parts: list[dict] = []
    cur: dict = {}

    def on_part_begin():
        cur.clear()
        cur.update(headers={}, data=bytearray(), field=b"", value=b"")

    def on_header_field(data, start, end):
        cur["field"] += data[start:end]

    def on_header_value(data, start, end):
        cur["value"] += data[start:end]

    def on_header_end():
        cur["headers"][cur["field"].lower()] = cur["value"]
        cur["field"], cur["value"] = b"", b""

    def on_part_data(data, start, end):
        cur["data"] += data[start:end]

    def on_part_end():
        if len(parts) >= max_parts:
            raise VoiceHTTPError("bad_field", "too many multipart fields", 400)
        parts.append({"headers": dict(cur["headers"]), "data": bytes(cur["data"])})

    p = MultipartParser(boundary, callbacks={
        "on_part_begin": on_part_begin, "on_header_field": on_header_field, "on_header_value": on_header_value,
        "on_header_end": on_header_end, "on_part_data": on_part_data, "on_part_end": on_part_end})
    try:
        p.write(body)
        p.finalize()
    except VoiceHTTPError:
        raise
    except Exception as e:  # noqa: BLE001
        raise VoiceHTTPError("bad_field", "the multipart body could not be read", 400) from e
    out: dict[str, bytes] = {}
    for part in parts:
        disp = part["headers"].get(b"content-disposition")
        if not disp:
            continue
        _, opts = parse_options_header(disp)
        name = (opts.get(b"name") or b"").decode("utf-8", "replace")
        if name and name not in out:
            out[name] = part["data"]
    return out


def _text_field(fields: dict[str, bytes], name: str, default: str | None = None) -> str | None:
    v = fields.get(name)
    if v is None:
        return default
    return v.decode("utf-8", "replace").strip()


async def _json_body(request: Request, cap: int = 16 * 1024) -> dict:
    ctype = (request.headers.get("content-type") or "").split(";")[0].strip().lower()
    if ctype != "application/json":
        raise VoiceHTTPError("json_only", "Send Content-Type: application/json.", 415)
    raw = await _read_body(request, cap)
    try:
        b = json.loads(raw or b"{}")
    except ValueError as e:
        raise VoiceHTTPError("bad_field", "The body is not JSON.", 400) from e
    if not isinstance(b, dict):
        raise VoiceHTTPError("bad_field", "The body must be a JSON object.", 400)
    return b


def _session(v, required: bool = True) -> str | None:
    if v is None and not required:
        return None
    if not isinstance(v, str) or not SESSION_RE.match(v):
        raise VoiceHTTPError("bad_field", "session must be 16-64 characters of A-Z a-z 0-9 _ -", 400)
    return v


def _lang(v, name: str = "lang") -> str:
    if v not in SUPPORTED:
        raise VoiceHTTPError("bad_field", f"{name} must be one of en, de, fr, it", 400)
    return v


def create_app(settings: VoiceSettings | None = None, transport=None) -> FastAPI:
    settings = settings or VoiceSettings.from_env()
    _configure_logging()
    svc = VoiceService(settings, transport=transport)

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        log.info("voice service: engine=%s mode=%s preload=%s textlid=%s reply=%s max_turn_s=%g MemAvailable=%s MB",
                 svc.host.name, settings.mode, settings.preload, svc.textlid.active, settings.reply_mode,
                 settings.max_audio_s, mem_available_mb())
        warm = None
        if settings.preload and not svc.offline:
            svc.host.start_background_load()
        if (settings.preload if settings.tts_warm is None else settings.tts_warm) and settings.mode != "replay":
            # 5 Dec: load every Piper voice once Piper answers, so /health tells the truth and no first line waits
            warm = asyncio.get_running_loop().create_task(svc.tts.warm_when_up())
        yield
        if warm is not None and not warm.done():
            warm.cancel()

    async def guard(request: Request) -> None:
        """The origin rule of the main server's api_guard, checked again for direct calls on this port."""
        if request.method in ("GET", "HEAD", "OPTIONS"):
            return
        origin = request.headers.get("origin")
        if origin is not None:
            host = (request.headers.get("host") or "").lower()
            if origin.lower() not in (f"http://{host}", f"https://{host}"):
                raise VoiceHTTPError("cross_origin", "Requests from another origin are not accepted.", 403)

    app = FastAPI(title="Hemy voice", docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan,
                  dependencies=[Depends(guard)])
    app.state.voice = svc

    @app.exception_handler(VoiceHTTPError)
    async def _voice_error(_: Request, e: VoiceHTTPError):
        return _err(e.code, e.message, e.status)

    @app.post("/api/voice/listen")
    async def listen(request: Request):
        ctype = request.headers.get("content-type") or ""
        if not ctype.lower().startswith("multipart/form-data"):
            raise VoiceHTTPError("multipart_only", "Send multipart/form-data with the audio.", 415)
        body = await _read_body(request, settings.max_body)
        fields = parse_multipart(body, ctype)
        del body
        sid = _session(_text_field(fields, "session"))
        ui_lang = _lang(_text_field(fields, "ui_lang"), "ui_lang")
        ui_source = _text_field(fields, "ui_source", "default") or "default"
        if ui_source not in UI_SOURCES:
            raise VoiceHTTPError("bad_field", "ui_source must be default, tap or auto", 400)
        # 5 Dec: decode=heard (Ask Hemy) decodes the transcript in the heard language when Whisper is sure and adds
        # "transcript_lang" to the answer; without the field everything is as before (the identity check)
        decode = _text_field(fields, "decode", "rule") or "rule"
        if decode not in ("rule", "heard"):
            raise VoiceHTTPError("bad_field", "decode must be rule or heard", 400)
        audio = fields.pop("audio", None)
        if audio is None:
            raise VoiceHTTPError("bad_audio", "The field 'audio' is missing.", 400)
        if svc.offline:
            raise VoiceHTTPError("voice_offline", "Voice is off in replay mode.", 503)
        try:
            return JSONResponse(await svc.listener.listen(audio, sid, ui_lang, ui_source, decode_mode=decode),
                                headers={"Cache-Control": "no-store"})
        except AudioError as e:
            raise VoiceHTTPError(e.code, e.message, e.status) from None
        except BusyError:
            raise VoiceHTTPError("busy", strings.line("one_at_a_time", ui_lang), 429) from None
        except EngineError as e:
            raise VoiceHTTPError(e.code, e.message, 503) from None

    @app.post("/api/voice/reply")
    async def reply(request: Request):
        b = await _json_body(request)
        text = b.get("text")
        if not isinstance(text, str) or not text.strip():
            raise VoiceHTTPError("bad_field", "text is missing", 400)
        lang = _lang(b.get("lang"))
        sid = _session(b.get("session"), required=False)
        context = b.get("context") if b.get("context") in ("lobby", "checkin") else "lobby"
        st = svc.sessions.peek(sid) if sid else None
        res = await svc.replier.reply(text, lang, context, st.last_reason if st else None)
        log.info("voice reply: source=%s lang=%s ms=%d", res["source"], lang, res["ms"])
        return JSONResponse(res, headers={"Cache-Control": "no-store"})

    @app.post("/api/voice/tts")
    async def tts(request: Request):
        b = await _json_body(request)
        text = b.get("text")
        if not isinstance(text, str) or not text.strip():
            raise VoiceHTTPError("bad_field", "text is missing", 400)
        if len(text) > MAX_CHARS:
            raise VoiceHTTPError("too_long", f"At most {MAX_CHARS} characters.", 413)
        # 5 Dec: any language code; one without a voice in the chosen engine (and in Piper) answers 422 no_voice,
        # and the page stays silent. "engine" (added by the main server from the staff page's choice): piper |
        # elevenlabs; missing or unknown means piper. X-Hemy-TTS-Engine names the engine that really spoke.
        lang = b.get("lang")
        if not isinstance(lang, str) or not LANG_RE.match(lang):
            raise VoiceHTTPError("bad_field", "lang must be a language code such as en, de, fr, it, ru, uk", 400)
        engine = b.get("engine") if b.get("engine") in ("piper", "elevenlabs") else "piper"
        # 5 Dec 13:10: the line's own letters win over the code that came with it (a Russian answer is never given
        # to the English voice, whatever the page says); logged with the two codes only, never the text
        said_lang = spoken_lang(text, lang)
        if said_lang != lang:
            log.info("voice tts: lang %s -> %s (the line's script)", lang, said_lang)
            lang = said_lang
        try:
            wav, cached, used = await svc.speech.speak(text, lang, engine)
        except NoVoice:
            return _err("no_voice", f"No voice for {lang} in this engine.", 422, lang=lang)
        except TTSError as e:
            raise VoiceHTTPError("tts_offline", str(e), 503) from None
        return Response(wav, media_type="audio/wav", headers={"Cache-Control": "no-store",
                                                              "X-Hemy-TTS-Cache": "hit" if cached else "miss",
                                                              "X-Hemy-TTS-Engine": used})

    @app.get("/api/voice/health")
    async def health():
        tts = await svc.tts.status()
        svc.eleven.maybe_check()           # 5 Dec: key and characters left, in the background (no text sent)
        ok = (not svc.offline) and svc.host.state != "failed"
        body = {
            "ok": ok, "engine": svc.host.name, "loaded": svc.host.loaded, "busy": svc.listener.busy,
            "mode": settings.mode,
            "models": {"whisper": WHISPER_ID if svc.host.name != "fake" else "fake", "vad": VAD_ID,
                       "textlid": TEXTLID_ID if svc.textlid.active else None, "tts": dict(VOICES)},
            # tts_ok: all four voices can speak now (Piper answers, the files are there, no last synthesis failed);
            # tts_langs: the languages that can (5 Dec). max_turn_s: the longest turn /listen takes.
            "tts_ok": tts["ok"], "tts_langs": tts["langs"], "max_turn_s": settings.max_audio_s,
            # 5 Dec: the two speech engines (the staff page's voice switch reads this through the main server)
            "engines": {"piper": {"langs": tts["langs"]}, "elevenlabs": svc.eleven.state()},
            "tts_last_engine": svc.speech.last_engine,
            "mem_available_mb": mem_available_mb(), "rule": rule_settings(),
        }
        if tts["missing"]:
            body["tts_missing"] = tts["missing"]
        if svc.host.state == "failed" and svc.host.error:
            body["error"] = svc.host.error.code
        elif svc.host.state == "loading":
            body["error"] = "voice_loading"
        return JSONResponse(body, headers={"Cache-Control": "no-store"})

    @app.post("/api/voice/end")
    async def end(request: Request):
        b = await _json_body(request)
        svc.sessions.end(_session(b.get("session")))
        return {"ok": True}

    if settings.dev and WEB.is_dir():
        from fastapi.staticfiles import StaticFiles
        app.mount("/static", StaticFiles(directory=str(WEB)), name="static")

        @app.get("/")
        async def root():
            return RedirectResponse("/static/voice/" if (WEB / "voice").is_dir() else "/static/")

    return app


app = create_app()
