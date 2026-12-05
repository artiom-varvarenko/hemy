"""Stage settings (staff page, Sat 5 Dec 2026): which model answers and which voice speaks, switched while the server
runs. GET and POST /api/staff/demo need the staff token. A switch is kept in <HEMY_STATE>/demo.json and applied at
start; without the file the settings decide, exactly as before.

- Model: local (the laptop's Apertus 8B alone), api-8b or api-70b (the event's API first, the laptop as fallback);
  hemy.llm.LLM.set_choice does the switch for the next call and resets the breakers.
- Voice: local (Piper) or elevenlabs. The speech forwarder (POST /api/voice/tts, registered before the voice role's
  forwarder) adds "engine": "piper" | "elevenlabs" to the JSON it forwards, and passes on the voice service's
  X-Hemy-TTS-Engine header, which names the engine that really spoke; the last one is shown on the panel.
- Nothing secret in any reply: no key, no address, no text that was spoken.
"""
from __future__ import annotations

import json
import logging
import os
import time
from pathlib import Path
from typing import Any, Callable

import httpx
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse, Response

from . import config
from . import llm as L
from . import voice_api as V

log = logging.getLogger("hemy.demo")

FILE = "demo.json"
LLM_CHOICES = (("local", "Laptop · Apertus 8B"), ("api-8b", "Event API · Apertus 8B"),
               ("api-70b", "Event API · Apertus 70B"))
VOICE_CHOICES = (("local", "Local voices"), ("elevenlabs", "ElevenLabs"))
ENGINE_OF = {"local": "piper", "elevenlabs": "elevenlabs"}
ENGINES = ("piper", "elevenlabs")
VOICE_HEALTH_S = 5.0          # the voice service's health is asked at most this often
TTS_TIMEOUT_CLOUD = 14.0      # ElevenLabs may take longer than the local voices' 10 s
PASS_HEADERS = ("content-type", "cache-control", "x-hemy-tts-cache", "x-hemy-tts-engine")


def _short(v: Any, n: int = 160) -> str:
    return str(v or "")[:n]


class Stage:
    """The two stage choices of one server. The model's choice lives in the porter's LLM client; this object keeps
    the voice choice, the last engine that spoke, and the file."""

    def __init__(self, state_dir: Path):
        self.path = Path(state_dir) / FILE
        self.voice = "local"
        self.last_engine: str | None = None
        self.last_engine_at = 0.0
        self.voice_at = 0.0       # when the voice was last switched (a fallback is only shown for lines after it)
        self._vh: tuple[float, dict | None] = (0.0, None)

    # ---------------------------------------------------------------------------------------- file
    def stored(self) -> dict:
        try:
            d = json.loads(self.path.read_text(encoding="utf-8"))
            return d if isinstance(d, dict) else {}
        except FileNotFoundError:
            return {}
        except Exception as e:  # noqa: BLE001
            log.warning("%s not readable (%s): the settings decide", self.path.name, type(e).__name__)
            return {}

    def save(self, **kw: str) -> None:
        d = {**self.stored(), **kw}
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(d, indent=1) + "\n", encoding="utf-8")
        os.replace(tmp, self.path)

    def apply(self, porter: Any) -> None:
        """At start: the stored choices win over HEMY_LLM_PRIMARY. A stored API choice without a key stays with the
        settings (logged); an unknown value is ignored."""
        d = self.stored()
        if d.get("voice") in ENGINE_OF:
            self.voice = d["voice"]
        choice = d.get("llm")
        client = getattr(porter, "llm", None)
        if choice in L.STAGE_CHOICES and client is not None and hasattr(client, "set_choice"):
            try:
                client.set_choice(choice)
            except ValueError as e:
                log.warning("stage choice %s from %s not applied: %s", choice, self.path.name, e)
        if d:
            log.info("stage settings from %s: model %s, voice %s", self.path.name,
                     getattr(client, "current_choice", lambda: "none")(), self.voice)

    # ---------------------------------------------------------------------------------------- voice service
    async def voice_health(self) -> dict | None:
        ts, cached = self._vh
        if time.monotonic() - ts < VOICE_HEALTH_S:
            return cached
        try:
            async with httpx.AsyncClient(timeout=1.5) as c:
                r = await c.get(f"{V.voice_url()}/api/voice/health")
            d = r.json() if r.status_code in (200, 503) else None
            d = d if isinstance(d, dict) else None
        except Exception:  # noqa: BLE001
            d = None
        self._vh = (time.monotonic(), d)
        return d

    # ---------------------------------------------------------------------------------------- status
    async def status(self, porter: Any, speech_route: bool) -> dict:
        client = getattr(porter, "llm", None)
        live = client is not None and hasattr(client, "set_choice")
        api_ok, api_why = L.api_ready()
        llm_choices = []
        for cid, label in LLM_CHOICES:
            if not live:
                ok, why = False, "This server runs without a model (replay mode)."
            elif cid == "local":
                ok, why = True, ""
            else:
                ok, why = api_ok, api_why
            llm_choices.append({"id": cid, "label": label, "available": ok, "why_not": "" if ok else why})
        answering = None
        last = None
        if live:
            try:
                answering = client.route_status()
            except Exception:  # noqa: BLE001
                answering = None
            if client.last_call:
                last = {k: v for k, v in client.last_call.items() if k != "at"}
                last["age_s"] = int(max(0.0, time.time() - client.last_call.get("at", time.time())))
        llm = {"choice": client.current_choice() if live else "local", "choices": llm_choices,
               "answering": answering, "last": last}

        vh = await self.voice_health()
        engines = (vh or {}).get("engines") if isinstance((vh or {}).get("engines"), dict) else {}
        piper = engines.get("piper") if isinstance(engines.get("piper"), dict) else {}
        eleven = engines.get("elevenlabs") if isinstance(engines.get("elevenlabs"), dict) else {}
        local_langs = piper.get("langs") if isinstance(piper.get("langs"), list) else (
            (vh or {}).get("tts_langs") if isinstance((vh or {}).get("tts_langs"), list) else [])
        el_langs = eleven.get("langs") if isinstance(eleven.get("langs"), list) else []
        if vh is None:
            el_ok, el_why = False, "The voice service is not reachable."
        elif not eleven:
            el_ok, el_why = False, "This voice service has no ElevenLabs voice (an older version)."
        else:
            el_ok = bool(eleven.get("ready"))
            el_why = "" if el_ok else (_short(eleven.get("why_not")) or "ElevenLabs is not ready on the voice service.")
        if not speech_route:
            el_ok, el_why = False, "Speech is off on this server (HEMY_VOICE_ANSWERS is not on)."
        # the local voices can always be chosen where speech exists (also to go back while the voice service is down)
        voice_choices = [{"id": "local", "label": "Local voices", "available": speech_route,
                          "why_not": "" if speech_route else "Speech is off on this server (HEMY_VOICE_ANSWERS is not on)."},
                         {"id": "elevenlabs", "label": "ElevenLabs", "available": el_ok, "why_not": "" if el_ok else el_why}]
        voice = {"choice": self.voice, "choices": voice_choices,
                 "langs": {"local": [str(x)[:8] for x in local_langs], "elevenlabs": [str(x)[:8] for x in el_langs]},
                 "last_engine": self.last_engine,
                 "last_age_s": int(time.time() - self.last_engine_at) if self.last_engine else None,
                 # the chosen engine did not speak the last line (the voice service fell back to the local voices)
                 "fallback": bool(self.last_engine and self.last_engine_at >= self.voice_at
                                  and self.last_engine != ENGINE_OF.get(self.voice, "piper")),
                 "speaking": speech_route and config.setting("HEMY_SPEAK") == "on",
                 "reachable": vh is not None}
        return {"llm": llm, "voice": voice}


def make_router(H: Callable[[], Any], staff: list, speech_route: bool) -> APIRouter:
    """The stage routes. speech_route: the voice routes exist on this server (HEMY_VOICE_ANSWERS=on); only then is
    the speech forwarder registered (before the voice role's, so this one answers /api/voice/tts)."""
    router = APIRouter()

    def stage() -> Stage:
        h = H()
        st = getattr(h, "stage", None)
        if st is None:
            st = h.stage = Stage(h.settings.state_dir)
        return st

    def no_store(d: dict, status: int = 200) -> JSONResponse:
        return JSONResponse(d, status_code=status, headers={"Cache-Control": "no-store"})

    @router.get("/api/staff/demo", dependencies=staff)
    async def demo_get():
        return no_store(await stage().status(H().porter, speech_route))

    @router.post("/api/staff/demo", dependencies=staff)
    async def demo_post(request: Request):
        try:
            b = json.loads((await request.body())[:2000] or b"{}")
        except Exception:  # noqa: BLE001
            b = None
        if not isinstance(b, dict) or not ({"llm", "voice"} & set(b)):
            return no_store({"error": "bad_request", "message": "Send {\"llm\": ...} or {\"voice\": ...}."}, 400)
        st, h = stage(), H()
        cur = await st.status(h.porter, speech_route)
        if "llm" in b:
            c = b.get("llm")
            opt = next((x for x in cur["llm"]["choices"] if x["id"] == c), None)
            if opt is None:
                return no_store({"error": "bad_choice", "message": "llm must be local, api-8b or api-70b."}, 400)
            if not opt["available"]:
                return no_store({"error": "not_available", "message": opt["why_not"]}, 409)
            try:
                h.porter.llm.set_choice(c)
            except ValueError as e:
                return no_store({"error": "not_available", "message": _short(e)}, 409)
            st.save(llm=c)
        if "voice" in b:
            c = b.get("voice")
            opt = next((x for x in cur["voice"]["choices"] if x["id"] == c), None)
            if opt is None:
                return no_store({"error": "bad_choice", "message": "voice must be local or elevenlabs."}, 400)
            if c != "local" and not opt["available"]:
                return no_store({"error": "not_available", "message": opt["why_not"]}, 409)
            st.voice = c
            st.voice_at = time.time()
            st.save(voice=c)
            log.info("stage switch: voice %s", c)
        return no_store(await st.status(h.porter, speech_route))

    if speech_route:
        @router.post("/api/voice/tts")
        async def voice_tts(request: Request) -> Response:
            """The page's speech request, forwarded with "engine" from the stage choice (a page cannot choose)."""
            body = await V._body(request)
            if body is None:
                return V._error("too_long", "At most 1024 KB per request.", 413)
            st = stage()
            engine = ENGINE_OF.get(st.voice, "piper")
            content = body
            try:
                d = json.loads(body or b"null")
                if isinstance(d, dict):
                    d["engine"] = engine
                    content = json.dumps(d, ensure_ascii=False).encode("utf-8")
            except Exception:  # noqa: BLE001
                pass   # not JSON: forwarded unchanged, the voice service answers with its own error
            timeout = TTS_TIMEOUT_CLOUD if engine == "elevenlabs" else V.TIMEOUTS["tts"]
            try:
                async with httpx.AsyncClient(timeout=timeout) as c:
                    r = await c.post(f"{V.voice_url()}/api/voice/tts", content=content,
                                     headers={"content-type": "application/json"})
            except httpx.HTTPError:
                return V._error("voice_offline", "The voice service is not running; use the touch screen.", 503)
            out = {k: v for k, v in r.headers.items() if k.lower() in PASS_HEADERS}
            out.setdefault("cache-control", "no-store")
            if r.status_code == 200:
                spoke = (r.headers.get("x-hemy-tts-engine") or "piper").strip().lower()
                st.last_engine = spoke if spoke in ENGINES else "piper"
                st.last_engine_at = time.time()
            return Response(content=r.content, status_code=r.status_code, headers=out)

    return router
