"""Hemy HTTP API (contract section 8), live events (section 9) and the pages.

Run with src/run.sh (development) or src/tools/release.sh (the event's server); both bind 127.0.0.1.
Errors are {"error": code, "message": text} with a 4xx status.

Who may call what (docs/HARDENING.md):
  guest routes   /, /privacy, /door/{room}, /api/health, /api/clock, /api/catalog, /api/checkin/*,
                 /api/assistant/*, /api/lostkey/*, /api/door/{room}: no login (the robot screen, guests' phones)
  staff routes   /desk, /staff, /audience, /api/desk/*, /api/staff/*: the staff token (cookie set by
                 /staff?key=TOKEN, or the header X-Hemy-Staff)
  events         /api/stream and /api/events/recent: every event with the token; without it only the public
                 view of key_issued (events.public_view): no session id, question, evidence, weight or score
"""
from __future__ import annotations

import asyncio
import hmac
import html
import json
import logging
import math
import mimetypes
import os
import re
import time
from contextlib import asynccontextmanager
from datetime import datetime, timedelta
from typing import Any
from urllib.parse import parse_qs, urlencode

from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from sse_starlette.sse import EventSourceResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from . import __version__, config
from .checkin import HotelOps
from .config import NIGHT_NUMBER, WEB_DIR, HotelClock, Settings, hotel_night, iso
from . import nightcall
from .llm import tag_event as _llm_tag
from . import demo as _demo   # the staff page's stage settings (model, voice): GET/POST /api/staff/demo
from . import assistant as A
from .assistant import lost_key_intent, lost_key_start, parse_spoken_room
from .engine import EngineError, LostKeyEngine, ReplayPorter, ReportInput, mask_room
from .events import EventBus, night_key_end
from .i18n import TEXT, lang_or_en, t
from .questions import QuestionBank
from .store import HotelData, StateDB

log = logging.getLogger("hemy.api")
# The venv's Python has no system mime.types: without these, fonts and the character go out as octet-stream.
for _ext, _type in ((".woff2", "font/woff2"), (".svg", "image/svg+xml"), (".mjs", "text/javascript"),
                    (".webmanifest", "application/manifest+json")):
    mimetypes.add_type(_type, _ext)



class _QuietAccessLog(logging.Filter):
    """uvicorn's access log keeps the path only: no query string (a ?key= staff link must never reach a log
    file) and no lost-key session, check-in or night call id (whoever reads the log could fetch that session's
    result, or the key the night manager released)."""
    _IDS = re.compile(r"(/api/(?:lostkey/call|staff/call|lostkey|checkin)/)[A-Za-z0-9_-]{6,}(?=/|$)")

    def filter(self, record: logging.LogRecord) -> bool:
        a = record.args
        if isinstance(a, tuple) and len(a) >= 3 and isinstance(a[2], str):
            path = self._IDS.sub(r"\1…", a[2].split("?", 1)[0])
            if path != a[2]:
                record.args = a[:2] + (path,) + a[3:]
        return True


logging.getLogger("uvicorn.access").addFilter(_QuietAccessLog())

STAFF_HEADER = "x-hemy-staff"
STAFF_PAGES = ("/desk", "/staff", "/audience")
STAFF_COOKIE_DAYS = 7
PUBLIC_STREAMS_MAX = 40   # open event streams without the staff token (door phones); more are refused
# A finished kiosk check-in proves its room to the assistant routes for settings.checkin_proof_min minutes
# (HEMY_CHECKIN_PROOF_MIN, 30 before the night pass), for at most settings.checkin_proof_uses topics and as many
# requests (HEMY_CHECKIN_PROOF_USES, no limit before).
FIND_QUEUE_MAX_S = 4.0    # booking searches wait their turn (HEMY_FIND_EVERY_S); a longer queue is refused (429)
RESPONSE_MS_MAX = 600_000
SPOKEN_MAX_CHARS = 300    # wave 2 A: a transcript longer than this is cut (docs/night/WAVE2.md 3.1)
SPOKEN_FAILS_TTL_S = 900  # the per-question count of spoken answers not understood is kept in memory this long
SPOKEN_FAILS_MAX = 2000
LOSTKEY_INTENT_WAIT_S = 3.0   # wave 2 B: Apertus's reading of "I lost my key" waits at most this long
ROOM_DIGITS_MAX = max(len(r) for r in config.all_rooms())   # Saturday (R10): the hotel's longest room number
REQUEST_DAY = False           # Saturday (R13): /api/assistant/request does not take a day (not proved safe yet)

REPORT_EVERY_S = 300      # the morning report shares Apertus's single slot with the guests: at most this often

PORTER_METHODS = ("health", "choose_question", "phrase_question", "label_answer", "screen_remark", "say",
                  "answer_info", "morning_report")
ATTEMPT_KINDS = ("genuine", "stranger", "watched", "companion", "told")


def load_porter() -> tuple[Any, str | None]:
    """The porter builder's hemy.porter if it imports and has every contract method; else the replay stub."""
    try:
        from hemy.porter import porter as p   # noqa: WPS433 (import inside on purpose)
        missing = [m for m in PORTER_METHODS if not callable(getattr(p, m, None))]
        if missing:
            raise AttributeError(f"porter lacks {missing}")
        return p, None
    except Exception as e:  # missing or broken module: never stop the server
        log.warning("hemy.porter unavailable (%r): using the built-in ReplayPorter", e)
        return ReplayPorter(), repr(e)


class Hemy:
    """Everything the routes need, created on first use (so importing this module touches nothing)."""

    def __init__(self, settings: Settings, porter: Any = None, clock: HotelClock | None = None):
        self.settings = settings
        self.hotel = HotelData(settings.data_dir)
        self.db = StateDB(settings.state_dir)
        if clock is None:
            off = settings.clock_offset_min if settings.clock_offset_min is not None else int(self.db.meta_get("clock_offset_min", 0) or 0)
            clock = HotelClock(off)
        self.clock = clock
        self.events = EventBus()
        self.bank = QuestionBank()
        self.porter_error = None
        if porter is None:
            porter, self.porter_error = load_porter()
        self.porter = porter
        self.engine = LostKeyEngine(self.hotel, self.db, self.bank, porter, self.events, clock, pad_ms=settings.pad_ms)
        self.engine.configure(settings)   # the night pass's rules (config.PASS_SETTINGS)
        if hasattr(porter, "on_event") and not isinstance(porter, ReplayPorter):
            # the porter publishes 'porter' events itself (job, ms, ok = the model's output passed its checks)
            # two models (HEMY_LLM_PRIMARY=api): the event also names the one that answered ("llm"; llm.tag_event)
            porter.on_event = lambda ev: self.events.publish("porter", _llm_tag(ev))
            self.engine.porter_emits = True
        # stage settings (<HEMY_STATE>/demo.json, written only by the staff page's switch): they win over the
        # settings at start; no file = the settings decide, as before
        self.stage = _demo.Stage(settings.state_dir)
        self.stage.apply(porter)
        self._report_task: asyncio.Task | None = None
        self.ops = HotelOps(self.hotel, self.db, self.events, clock)
        self.ops.hotel_state = self.engine.hotel_state
        self._health: tuple[float, dict | None] = (0.0, None)
        self._report: tuple[str, str] = ("", "")
        self._report_at = 0.0                 # monotonic time of the last Apertus report (one slot: not too often)
        self.info_gate = asyncio.Semaphore(1)   # one hotel-information call to Apertus at a time
        self.public_streams = 0
        self._find_next = 0.0                 # monotonic time of the next booking search's turn

    @property
    def mode(self) -> str:
        pm = getattr(self.porter, "mode", None)
        if self.settings.mode == "replay" or pm == "replay":
            return "replay"
        return "live"

    async def llm_health(self) -> dict:
        ts, cached = self._health
        if cached is not None and time.monotonic() - ts < 10:
            return cached
        try:
            h = await asyncio.wait_for(self.porter.health(), 4.0)
            h = h if isinstance(h, dict) else {"ok": False}
        except Exception as e:
            h = {"ok": False, "error": repr(e)}
        self._health = (time.monotonic(), h)
        return h


def _llm_route(h) -> dict | None:
    """Two models: llm.LLM.route_status() of the porter's client (no address, no key); None = local only."""
    fn = getattr(getattr(h.porter, "llm", None), "route_status", None)
    try:
        return fn() if callable(fn) else None
    except Exception:  # noqa: BLE001
        return None


ASK_CALLS_PER_MIN = 3            # POST /api/assistant/call: at most this many night-manager calls a minute (open route)


def _two_ways_lk(h: "Hemy", sid: str, text: str) -> dict | None:
    """During the lost-key questions: "I don't want to answer", "is there another way?", "why do you ask?" (word
    lists, before any model call) -> the fixed two-ways line in the session's language. Nothing else changes: no
    score, no trace entry, no counter, the same question stays open. None: not such a remark, or no open session."""
    if not A.two_ways_remark(text):
        return None
    row = h.db.session_get(sid) if isinstance(sid, str) else None
    st = (row or {}).get("state") or {}
    if not row or row.get("status") == "done" or st.get("result") or not st.get("current"):
        return None
    lg = A.fixed_lang6(str(row.get("lang") or "en")[:2].lower())
    return {"explain": "two_ways", "text": A.TWO_WAYS_LK[lg], "offer": ["continue", "call"]}


def _ask_info(h: "Hemy") -> dict:
    """The hotel facts the Ask answers come from: the porter's own copy of info.yaml, else the data folder's."""
    info = getattr(h.porter, "info", None)
    if not isinstance(info, dict) or not info:
        info = getattr(h, "_ask_info", None)
        if info is None:
            info = A.load_info(h.settings.data_dir)
            h._ask_info = info
    return info


def _err(code: str, message: str, status: int = 400) -> JSONResponse:
    return JSONResponse({"error": code, "message": message}, status_code=status)


def _no_constant(name: str) -> Any:
    raise ValueError(f"{name} is not JSON")


def _finite(text: str) -> float:
    x = float(text)
    if not math.isfinite(x):    # 1e400 parses as infinity
        raise ValueError("number out of range")
    return x


async def _body(request: Request) -> dict:
    raw = await request.body()
    if not raw.strip():
        return {}
    try:   # strict JSON: NaN, Infinity and numbers beyond a float are refused with 400, never a 500 later
        data = json.loads(raw, parse_constant=_no_constant, parse_float=_finite)
    except ValueError:
        raise EngineError("invalid_json", "Body must be JSON.")
    if not isinstance(data, dict):
        raise EngineError("invalid_json", "Body must be a JSON object.")
    return data


def _proved_room(h: "Hemy", cid: Any) -> str | None:
    """The room of a finished kiosk check-in, else None. The cid is known only to the kiosk visit that did the
    check-in (it is in no event and no log), so it proves that this visit belongs to that room."""
    c = h.db.checkin_get(str(cid)) if isinstance(cid, str) and cid else None
    if not c or c.get("step") != "done" or h.settings.checkin_proof_min <= 0:   # 0: a check-in proves nothing
        return None
    created = config.parse_ts(c.get("created"))
    if not created or h.clock.now() - created > timedelta(minutes=h.settings.checkin_proof_min):
        return None
    return str((c.get("data") or {}).get("room") or "") or None


def _use_proof(h: "Hemy", cid: Any, room: str, what: str) -> bool:
    """True when this check-in id proves `room` for one more `what` ("topic" or "request"), and counts the use.
    Night pass: the person at the screen right after a guest's check-in (a tailgater) has the same cid, so one cid
    proves at most HEMY_CHECKIN_PROOF_USES topics and requests, within HEMY_CHECKIN_PROOF_MIN minutes. Check and
    count happen without an await in between (one event loop: two requests cannot both take the last use)."""
    if not room or _proved_room(h, cid) != room:
        return False
    uses = h.settings.checkin_proof_uses
    if uses <= 0:
        return True
    c = h.db.checkin_get(str(cid))
    data = dict(c.get("data") or {})
    used = int(data.get(f"proved_{what}") or 0)
    if used >= uses:
        return False
    data[f"proved_{what}"] = used + 1
    h.db.checkin_put(str(cid), c["booking_ref"], c["lang"], c["created"], c["step"], data)
    return True


_LOGIN_PAGE = """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><meta name="robots" content="noindex">
<title>Staff · Hotel Apertus Basel</title>
<style>body{{font:18px/1.5 system-ui,sans-serif;margin:0;min-height:100vh;display:flex;align-items:center;
justify-content:center;background:#f4f1ec;color:#1c1917}}form{{max-width:26em;padding:2em}}
input,button{{font:inherit;padding:.6em .8em;border-radius:8px;border:1px solid #78716c}}
input{{width:100%;box-sizing:border-box;margin:.6em 0}}button{{background:#1c1917;color:#fff;cursor:pointer}}
p.err{{color:#b91c1c}}</style>
<form method="post" action="/staff-login" autocomplete="off">
<h1>Staff only</h1>
<p>This page is for the hotel team. Enter the staff token, or open the staff link from the runbook.</p>{error}
<input type="password" name="key" aria-label="Staff token" autofocus required>
<input type="hidden" name="next" value="{next}">
<button type="submit">Open</button>
</form></html>"""


def _login_page(next_path: str, wrong: bool = False) -> HTMLResponse:
    nxt = next_path if next_path in STAFF_PAGES else "/staff"
    body = _LOGIN_PAGE.format(next=html.escape(nxt, quote=True),
                              error='<p class="err">That token is not right.</p>' if wrong else "")
    return HTMLResponse(body, status_code=401, headers={"Cache-Control": "no-store", "Referrer-Policy": "no-referrer",
                                                        "X-Frame-Options": "DENY"})


def _page(name: str) -> Any:
    p = WEB_DIR / name / "index.html"
    headers = {"Cache-Control": "no-cache", "Referrer-Policy": "no-referrer"}
    if p.exists():
        return FileResponse(p, media_type="text/html", headers=headers)
    return HTMLResponse(f"<!doctype html><meta charset=utf-8><title>Hemy</title>"
                        f"<p style='font:20px sans-serif;padding:2em'>The {name} page is not built yet.</p>",
                        headers=headers)


class _HostCheck:
    """Refuse a request whose Host header does not name this server (DNS rebinding: a page on another site that
    resolves its own name to 127.0.0.1 would otherwise talk to the guest routes as "same origin"). Allowed:
    127.0.0.1, localhost and [::1] with the port the server listens on, plus HEMY_ALLOWED_HOSTS."""

    def __init__(self, app: Any, settings_of: Any):
        self.app, self.settings_of = app, settings_of

    async def __call__(self, scope: dict, receive: Any, send: Any) -> None:
        if scope.get("type") in ("http", "websocket"):
            st = self.settings_of()
            if st.host_check:
                host = ""
                for k, v in scope.get("headers") or []:
                    if k == b"host":
                        host = v.decode("latin-1").strip().lower()
                        break
                port = (scope.get("server") or (None, None))[1]
                mine = {f"{h}:{port}" for h in ("127.0.0.1", "localhost", "[::1]")}
                if port == 80:
                    mine |= {"127.0.0.1", "localhost", "[::1]"}
                if host not in mine and host not in st.allowed_hosts:
                    if scope["type"] == "websocket":
                        await send({"type": "websocket.close", "code": 1008})
                        return
                    resp = JSONResponse({"error": "bad_host", "message": "Unknown host name."}, status_code=400)
                    await resp(scope, receive, send)
                    return
        await self.app(scope, receive, send)


class _PublicStream(EventSourceResponse):
    """An event stream for a client without the staff token: gives its place back however it ends (also when the
    stream never started), exactly once."""
    release: Any = None

    async def __call__(self, scope: Any, receive: Any, send: Any) -> None:
        try:
            await super().__call__(scope, receive, send)
        finally:
            if self.release is not None:
                self.release()


def _names_read_by_this_build() -> set[str]:
    """Every HEMY_* name that appears in the hemy package's code (what this build can read)."""
    names: set[str] = set()
    for f in config.SRC_DIR.joinpath("hemy").glob("*.py"):
        try:
            names |= set(re.findall(r"HEMY_[A-Z0-9_]+", f.read_text(encoding="utf-8")))
        except OSError:
            pass
    return names


def create_app(settings: Settings | None = None, porter: Any = None, clock: HotelClock | None = None) -> FastAPI:
    holder: dict[str, Hemy] = {}

    def H() -> Hemy:
        if "h" not in holder:
            holder["h"] = Hemy(settings or Settings.from_env(), porter, clock)
        return holder["h"]

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        # Build everything at start: a broken data or state file stops the server here, with the traceback in
        # the log, instead of answering 500 to every guest while the process looks healthy.
        h = H()
        if settings is None and not h.hotel.stays:
            raise RuntimeError(f"no stays in {h.settings.data_dir} (pms.json missing or empty): every guest "
                               "would be sent to the night manager. Check HEMY_DATA.")
        if not h.settings.staff_token:
            log.warning("STAFF LOGIN IS OFF (HEMY_STAFF_TOKEN=off or an app built without a token): the desk, "
                        "staff and event routes are open to every client. Scratch test servers only.")
        yield

    # ------------------------------------------------------------ who is calling
    def _token_ok(value: Any) -> bool:
        tok = H().settings.staff_token
        return bool(tok) and isinstance(value, str) and hmac.compare_digest(value.encode(), tok.encode())

    def _cookie_name(request: Request) -> str:
        # cookies ignore ports: the name carries the port, so the preview and trial servers on the same host
        # neither receive nor overwrite the real server's staff cookie
        return f"hemy_staff_{request.url.port or (443 if request.url.scheme == 'https' else 80)}"

    def is_staff(request: Request) -> bool:
        if not H().settings.staff_token:
            return True                      # no staff login configured (tests, scratch servers)
        sent = request.headers.get(STAFF_HEADER)
        if not sent:
            auth = request.headers.get("authorization") or ""
            sent = auth[7:].strip() if auth[:7].lower() == "bearer " else None
        return _token_ok(sent) or _token_ok(request.cookies.get(_cookie_name(request)))

    async def staff_only(request: Request) -> None:
        if not is_staff(request):
            raise EngineError("staff_only", "Staff token required: open /staff?key=TOKEN in this browser, or send "
                              "the header X-Hemy-Staff (docs/HARDENING.md).", 401)

    async def api_guard(request: Request) -> None:
        """Every write under /api: JSON only, and never from another origin. A plain HTML form on another site
        (or on another port of this host, where SameSite cookies still travel) cannot post JSON, and a script
        there always sends its Origin."""
        if request.method in ("GET", "HEAD", "OPTIONS") or not request.url.path.startswith("/api/"):
            return
        origin = request.headers.get("origin")
        if origin is not None:
            host = (request.headers.get("host") or "").lower()
            if origin.lower() not in (f"http://{host}", f"https://{host}"):
                raise EngineError("cross_origin", "Requests from another origin are not accepted.", 403)
        if request.url.path.startswith("/api/voice/"):
            return   # the voice role's routes take audio (audio/L16); the origin rule above still holds for them
        ctype = (request.headers.get("content-type") or "").split(";")[0].strip().lower()
        has_body = request.headers.get("content-length") not in (None, "0") or "transfer-encoding" in request.headers
        if (ctype or has_body) and ctype != "application/json":
            raise EngineError("json_only", "Send Content-Type: application/json.", 415)

    STAFF = [Depends(staff_only)]
    # wave 2 (docs/night/WAVE2.md 1): read once here; a running server never changes behaviour
    VOICE_ANSWERS = config.setting("HEMY_VOICE_ANSWERS") == "on"
    LOSTKEY_INTENT = config.setting("HEMY_LOSTKEY_INTENT") == "on"
    OPEN_SHADOW = "HEMY_OPEN_ANSWERS" in config.PASS_SETTINGS and config.setting("HEMY_OPEN_ANSWERS") == "shadow"
    # Saturday 5 Dec (R8): Hemy speaks its own lines through the local Piper voices only with HEMY_SPEAK=on; the
    # voice routes exist only with HEMY_VOICE_ANSWERS=on, so health reports it with them (absent = off)
    SPEAK = config.setting("HEMY_SPEAK") == "on"
    app = FastAPI(title="Hemy, Hotel Apertus Basel", version=__version__, docs_url=None, redoc_url=None,
                  openapi_url=None, lifespan=lifespan, dependencies=[Depends(api_guard)])
    app.state.hemy = H
    app.add_middleware(_HostCheck, settings_of=lambda: H().settings)

    # ------------------------------------------------------------ errors
    @app.exception_handler(EngineError)
    async def _engine_error(_: Request, e: EngineError):
        return _err(e.code, e.message, e.status)

    @app.exception_handler(StarletteHTTPException)
    async def _http_error(_: Request, e: StarletteHTTPException):
        return _err("not_found" if e.status_code == 404 else "http_error", str(e.detail), e.status_code)

    @app.exception_handler(RequestValidationError)
    async def _validation_error(_: Request, e: RequestValidationError):
        return _err("invalid_request", "A parameter has the wrong type.", 422)

    @app.exception_handler(Exception)
    async def _server_error(_: Request, e: Exception):   # the traceback still goes to the server log
        return _err("server_error", "Something went wrong on our side. Please ask at the reception.", 500)

    # ------------------------------------------------------------ pages
    @app.get("/", include_in_schema=False)
    async def page_kiosk():
        return _page("kiosk")

    @app.get("/privacy", include_in_schema=False)
    async def page_privacy():
        return _page("privacy")

    def _set_staff_cookie(resp: Any, request: Request) -> None:
        resp.set_cookie(_cookie_name(request), H().settings.staff_token or "", max_age=STAFF_COOKIE_DAYS * 86400,
                        httponly=True, samesite="strict", path="/")

    def _staff_page(name: str):
        async def page(request: Request):
            path = request.url.path
            if "key" in request.query_params:
                # /staff?key=TOKEN: set the cookie and go on to the clean address, so the token stays out of the
                # address bar (the audience page is on the beamer), the history and the Referer header
                rest = [(k, v) for k, v in request.query_params.multi_items() if k != "key"]
                resp = RedirectResponse(path + ("?" + urlencode(rest) if rest else ""), status_code=303,
                                        headers={"Cache-Control": "no-store", "Referrer-Policy": "no-referrer"})
                if _token_ok(request.query_params.get("key")):
                    _set_staff_cookie(resp, request)
                return resp
            if not is_staff(request):
                return _login_page(path)
            resp = _page(name)
            resp.headers["X-Frame-Options"] = "SAMEORIGIN"
            return resp
        return page

    for _path in STAFF_PAGES:
        app.add_api_route(_path, _staff_page(_path.strip("/")), methods=["GET"], include_in_schema=False)

    @app.post("/staff-login", include_in_schema=False)
    async def staff_login(request: Request):
        form = parse_qs((await request.body())[:2000].decode("utf-8", "replace"))
        nxt = (form.get("next") or ["/staff"])[0]
        nxt = nxt if nxt in STAFF_PAGES else "/staff"
        if not _token_ok(((form.get("key") or [""])[0]).strip()):
            await asyncio.sleep(0.5)
            return _login_page(nxt, wrong=True)
        resp = RedirectResponse(nxt, status_code=303, headers={"Cache-Control": "no-store"})
        _set_staff_cookie(resp, request)
        return resp

    @app.get("/door/{room}", include_in_schema=False)
    async def page_door(room: str):
        return _page("door")

    @app.get("/static/stage", include_in_schema=False)
    @app.get("/static/stage/", include_in_schema=False)
    async def stage_index():   # the folder address of the pitch deck (StaticFiles serves no index.html)
        return RedirectResponse("/static/stage/index.html", status_code=307)

    app.mount("/static", StaticFiles(directory=str(WEB_DIR), check_dir=False), name="static")

    # ------------------------------------------------------------ general
    @app.get("/api/health")
    async def health():
        h = H()
        now = h.clock.now()
        llm = await h.llm_health() if h.mode == "live" else {"ok": False}
        extra: dict[str, Any] = {}
        if VOICE_ANSWERS:   # wave 2: absent = the old behaviour, so health with the settings off is byte-equal
            extra["voice_answers"] = True
        if OPEN_SHADOW:
            extra["open_answers"] = "shadow"
        if VOICE_ANSWERS:
            extra["speak"] = "on" if SPEAK else "off"
        return {**extra, "ok": True, "mode": h.mode, "model": h.settings.llm_name, "llm_ok": bool(llm.get("ok")),
                "clock": iso(now), "night": h.clock.is_night(now),
                "porter": "stub" if isinstance(h.porter, ReplayPorter) else "module", "version": __version__,
                "staff_auth": bool(h.settings.staff_token),
                # two models (HEMY_LLM_PRIMARY=api): primary, and whether each answered its last call; absent = local
                **({"llm_route": _llm_route(h)} if _llm_route(h) else {}),
                # HEMY_TEST_SWITCHES: may the robot screen honour its test switches (release.sh: off on :8000)
                "test_switches": bool(h.settings.test_switches),
                # HEMY_NIGHT_CALL (docs/night/NIGHT-CALL.md): the robot screen waits with the guest for the night
                # manager only when this is true and the result carries "help"
                "night_call": bool(h.settings.night_call),
                # the robot screen's settings (docs/night/KIOSK.md; config.py HEMY_KIOSK_*)
                "kiosk_key_idle_s": config._int_setting("HEMY_KIOSK_KEY_IDLE_S", 5, 600),
                "kiosk_dk_hint": config.setting("HEMY_KIOSK_DK_HINT") == "on",
                "kiosk_close_cancels": config.setting("HEMY_KIOSK_CLOSE_CANCELS") == "on"}

    @app.get("/api/clock")
    async def clock_get():
        s = H().clock.snapshot()
        return s

    @app.get("/api/catalog")
    async def catalog():
        # Saturday (R10, R13): the room pad's length and whether a request may carry a day
        h = H()
        # call: POST /api/assistant/call raises a night-manager call (HEMY_NIGHT_CALL=on), else it gives the number
        return {**h.hotel.fresh().catalog, "room_digits_max": ROOM_DIGITS_MAX, "request_day": REQUEST_DAY,
                "call": bool(h.settings.night_call)}

    @app.get("/api/stream")
    async def stream(request: Request):
        h = H()
        staff = is_staff(request)
        headers = {"Cache-Control": "no-cache", "X-Accel-Buffering": "no"}
        if staff:
            return EventSourceResponse(h.events.sse(staff=True), headers=headers)
        # the place is taken here, in the same step as the check (no await between): a burst of requests can no
        # longer all pass the check before the first stream starts
        if h.public_streams >= PUBLIC_STREAMS_MAX:
            raise EngineError("too_many_streams", "Too many open event streams.", 429)
        h.public_streams += 1
        done = {"released": False}

        def release() -> None:
            if not done["released"]:
                done["released"] = True
                h.public_streams -= 1

        async def gen():
            try:
                async for msg in h.events.sse(staff=False):
                    yield msg
            finally:
                release()
        resp = _PublicStream(gen(), headers=headers)
        resp.release = release
        return resp

    @app.get("/api/events/recent")
    async def events_recent(request: Request, limit: int = 50):
        return {"events": H().events.recent_view(limit, staff=is_staff(request))}

    # ------------------------------------------------------------ check-in (kiosk)
    @app.post("/api/checkin/find")
    async def checkin_find(request: Request):
        b = await _body(request)
        h = H()
        every = h.settings.find_every_s
        if every > 0 and any(h.settings.pad_ms.values()):   # (tests and tools build apps without pads: no wait)
            # night pass (HEMY_FIND_EVERY_S): one search per `every` seconds for the whole hotel. A search waits
            # for its turn; when the queue is longer than FIND_QUEUE_MAX_S it is refused with 429, which the kiosk
            # shows as "no booking found" (a guest typing a name never meets it)
            t = time.monotonic()
            turn = max(t, h._find_next)
            if turn - t > FIND_QUEUE_MAX_S:
                raise EngineError("busy", "Please try again in a moment.", 429)
            h._find_next = turn + every
            if turn > t:
                await asyncio.sleep(turn - t)
        return h.ops.find(str(b.get("query") or ""), b.get("lang"))

    @app.post("/api/checkin/walkin")
    async def checkin_walkin(request: Request):
        return H().ops.walkin(await _body(request))

    @app.post("/api/checkin/start")
    async def checkin_start(request: Request):
        b = await _body(request)
        return H().ops.start(str(b.get("booking_ref") or ""), b.get("lang"))

    @app.post("/api/checkin/{cid}/document")
    async def checkin_document(cid: str, request: Request):
        b = await _body(request)
        return H().ops.document(cid, b.get("kind"))

    @app.post("/api/checkin/{cid}/confirm")
    async def checkin_confirm(cid: str, request: Request):
        b = await _body(request)
        return H().ops.confirm(cid, b.get("registration"), b.get("notice_ack"))

    # ------------------------------------------------------------ assistant
    @app.post("/api/assistant/ask")
    async def assistant_ask(request: Request):
        """Ask Hemy (Saturday 5 Dec, rulings R1-R7). Body: text, lang (the screen's), room, context, cid, and from the
        new page history [{"q", "a"}] (untrusted, never stored or logged), via "text" | "voice", heard_lang. Reply:
        answer, topic, actions, logged, lang (the answer's language; present whenever the body carries history, via
        or heard_lang, or the answer's language is not the screen's), end = true when the guest closed the
        conversation, start = "lost_key" when the lost-key check should start."""
        b = await _body(request)
        h = H()
        text = str(b.get("text") or "").strip()[:500]
        screen = lang_or_en(b.get("lang"))
        room = str(b.get("room")).strip() if b.get("room") else None
        if not text:
            raise EngineError("missing_text", "Please ask a question.")
        via = b.get("via") if b.get("via") in ("text", "voice") else None
        heard = b.get("heard_lang") if isinstance(b.get("heard_lang"), str) else None
        new_page = any(k in b for k in ("history", "via", "heard_lang"))
        reply_lang = A.message_lang(text, screen, via, heard)     # R1: the message's language, decided by code
        fixed = A.fixed_lang(reply_lang)                            # the code's fixed lines: en for other languages

        def reply(res_lang: str, **kw) -> dict:
            out = dict(kw)
            if new_page or res_lang != screen:
                out["lang"] = res_lang
            return out

        history = A.clean_history(b.get("history"))                 # R2: at most 4 exchanges, 300 characters each
        if A.two_ways_ask(text, history):
            # captain (5 Dec): a lost key with "no questions", "another way?" or "why?": the two ways, in code
            lg6 = A.fixed_lang6(reply_lang)
            return {**reply(lg6, answer=A.TWO_WAYS[lg6], topic="other", actions=[], logged=False),
                    "offer": ["lost_key", "call"]}
        close = A.closing(text, len(history))                       # R5: in code, no model call
        if close and history and via != "voice" and A.neutral_words(text):
            # "ciao" or "merci" after an English conversation: the conversation's language, not the word's
            reply_lang = A.message_lang(history[-1]["q"], screen)
            fixed = A.fixed_lang(reply_lang)
        if close == "end":
            return {**reply(A.fixed_lang6(reply_lang), answer=A.ask_line("bye", reply_lang), topic="other",
                            actions=[], logged=False), "end": True}
        if close in ("thanks", "hello"):
            return reply(A.fixed_lang6(reply_lang), answer=A.ask_line(close, reply_lang), topic="other", actions=[],
                         logged=False)
        if LOSTKEY_INTENT and A.lost_key_scope(text):
            # Saturday: a message outside the code check (lost_key_scope) can never start the flow, so it does not
            # wait for Apertus's letter either (measured: up to 3 s per question when Apertus is busy)
            # wave 2 B (docs/night/WAVE2.md 4.1): "I lost my key" starts the lost-key flow on the robot screen. A hit
            # makes no info call, stores nothing and publishes nothing; staff get one audit line without the words.
            # Saturday (R6): the start needs the code check assistant.lost_key_scope as well (own room key or card
            # in trouble, or locked out); Apertus's letter alone never starts it.
            if h.info_gate.locked():   # another hotel question holds Apertus's slot: the word list alone decides
                hit, by, label = await lost_key_start(None, text, fixed, LOSTKEY_INTENT_WAIT_S)
            else:
                async with h.info_gate:   # one model call at a time from Ask, as for the info answer
                    hit, by, label = await lost_key_start(h.porter, text, fixed, LOSTKEY_INTENT_WAIT_S)
            if hit:
                h.db.audit(iso(h.clock.now()), "lostkey_intent", None, None, {"by": by, "label": label})
                lg6 = A.fixed_lang6(reply_lang)
                tap = A.ASK_LINES["lostkey_tap"][lg6] if lg6 in A.FIXED_EXTRA else t("lostkey_tap", lg6)
                return {**reply(lg6, answer=tap, topic="other", actions=[], logged=False), "start": "lost_key"}
        ok_answer =lambda r: isinstance(r, dict) and isinstance(r.get("answer"), str) and r["answer"].strip() != ""  # noqa: E731
        token = A.ASK_HISTORY.set(history)
        try:
            if h.info_gate.locked():
                # Apertus has one slot: a second hotel question at the same time is answered from the hotel facts by
                # code (info.yaml, the same facts as the model's), so a burst of questions can neither queue in front
                # of a lost-key guest nor trip the breaker
                res, _ms, _ok = await A.answer_info(None, text, reply_lang, None, _ask_info(h), history=history)
            else:
                async with h.info_gate:   # the room number is not needed to answer and is never sent to the model
                    res = await h.engine._porter("info", None, "answer_info", text, reply_lang, None, validate=ok_answer)
        finally:
            A.ASK_HISTORY.reset(token)
        cat = h.hotel.fresh().catalog
        topic = res.get("topic") if res.get("topic") in cat.get("hemy_topics", []) else "other"
        actions = [a for a in (res.get("actions") or []) if isinstance(a, dict)
                   and a.get("kind") in cat.get("request_kinds", [])]
        actions = [{"kind": a["kind"], "detail": str(a.get("detail") or "")[:60]} for a in actions][:3]
        logged = False
        if b.get("context") == "checkin" and room and _use_proof(h, b.get("cid"), room, "topic"):
            # Evidence only when this kiosk visit checked in to that room (the cid of its finished check-in), once
            # per check-in and within minutes of it. Without that proof nothing is stored: anyone can type a room
            # number. The typed topic only, never the text.
            logged = h.ops.log_topic(room, topic)
        res_lang = res.get("lang") if isinstance(res.get("lang"), str) and re.fullmatch(r"[a-z]{2}", res["lang"]) \
            else fixed
        out = reply(res_lang, answer=res["answer"].strip(), topic=topic, actions=actions, logged=logged)
        if new_page and A.names_way_out(out["answer"]):
            # the page offers "call the night manager" (POST /api/assistant/call) as well; only for the new page
            # (a body with history, via or heard_lang), so the old page's replies stay byte for byte (test_w2_off)
            out["offer"] = ["call"]
        return out

    ask_calls: list[float] = []      # POST /api/assistant/call: monotonic times of the last calls (this server)

    @app.post("/api/assistant/call")
    async def assistant_call(request: Request):
        """A guest at Ask Hemy who has no phone: "call the night manager". With HEMY_NIGHT_CALL=on a call for the
        staff page (the night-call list, reason "ask"; no room, no words) -> {ok: true, call_id, wait_s, number}; off,
        or more than ASK_CALLS_PER_MIN calls in the last minute from this server -> {ok: false, number}."""
        b = await _body(request)
        h = H()
        lang = lang_or_en(b.get("lang"))
        if not h.settings.night_call:
            return {"ok": False, "number": NIGHT_NUMBER}
        now_m = time.monotonic()
        ask_calls[:] = [x for x in ask_calls if now_m - x < 60.0]
        if len(ask_calls) >= ASK_CALLS_PER_MIN:
            return {"ok": False, "number": NIGHT_NUMBER, "reason": "busy"}
        ask_calls.append(now_m)
        now = h.clock.now()
        help_ = h.engine.open_call(None, None, None, lang, "ask", now)
        h.events.publish("handover", {"sid": None, "room": None, "lang": lang, "at": iso(now), "reason": "ask",
                                      "why": "ask", "call": help_["call"]})
        return {"ok": True, "call_id": help_["call"], "wait_s": help_["wait_s"], "number": NIGHT_NUMBER}

    @app.post("/api/assistant/request")
    async def assistant_request(request: Request):
        b = await _body(request)
        h = H()
        room = str(b.get("room") or "").strip()
        # A request typed at the kiosk is evidence for the lost-key questions only with the cid of this visit's
        # finished check-in to that room. Otherwise it is stored for the reception as unverified and is never
        # asked about; a room without a guest gets the same answer and nothing is stored.
        verified = bool(room) and _use_proof(h, b.get("cid"), room, "request")
        rec = h.ops.log_request(room, b.get("kind"), b.get("detail"), guest=True, verified=verified)
        lang = lang_or_en(b.get("lang"))
        key = "req_" + rec["kind"]
        conf = t(key, lang, detail=rec["detail"] or "") if key in TEXT else "OK"
        if not verified:
            conf = (conf + " " + t("req_unverified", lang)).strip()
        return {"ok": True, "confirmation": conf}

    # ------------------------------------------------------------ lost key
    @app.post("/api/lostkey/start")
    async def lostkey_start(request: Request):
        b = await _body(request)
        return await H().engine.start(b.get("room"), b.get("lang"))

    @app.get("/api/lostkey/{sid}/question")
    async def lostkey_question(sid: str):
        return await H().engine.question(sid)

    @app.post("/api/lostkey/{sid}/answer")
    async def lostkey_answer(sid: str, request: Request):
        b = await _body(request)
        oid = b.get("option_id")
        ft = b.get("free_text")
        if not oid and not (isinstance(ft, str) and ft.strip()):
            raise EngineError("missing_answer", "Send option_id or free_text.")
        rms = b.get("response_ms")   # from the browser: logged for staff, never used in the decision
        rms = max(0, min(RESPONSE_MS_MAX, int(rms))) if type(rms) in (int, float) and math.isfinite(rms) else None
        return await H().engine.answer(sid, str(b.get("qid") or ""), str(oid) if oid else None,
                                       ft if isinstance(ft, str) else None, rms)

    @app.post("/api/lostkey/{sid}/say")
    async def lostkey_say(sid: str, request: Request):
        b = await _body(request)
        text = str(b.get("text") or "").strip()
        if not text:
            raise EngineError("missing_text", "Send text.")
        tw = _two_ways_lk(H(), sid, text)
        if tw:
            return tw
        return await H().engine.say(sid, text)

    @app.post("/api/lostkey/{sid}/cancel")
    async def lostkey_cancel(sid: str):
        return await H().engine.cancel(sid)

    @app.post("/api/lostkey/handover")
    async def lostkey_handover(request: Request):
        """The robot screen sends a guest to the night manager without a decision (the guest asked for a person,
        or a call failed): tell the staff and desk pages, so that somebody actually comes. No room is needed."""
        b = await _body(request)
        return H().engine.handover(b.get("sid") if isinstance(b.get("sid"), str) else None, b.get("lang"),
                                   "guest_asked" if b.get("reason") != "error" else "error")

    # ------------------------------------------------------------ stage settings (hemy/demo.py, staff token)
    # GET/POST /api/staff/demo; with the voice routes also the speech forwarder, registered first so that it answers
    # /api/voice/tts (it adds the stage's "engine" and passes on X-Hemy-TTS-Engine)
    app.include_router(_demo.make_router(H, STAFF, VOICE_ANSWERS))

    # ------------------------------------------------------------ wave 2 A: spoken answers (docs/night/WAVE2.md 3)
    if VOICE_ANSWERS:   # off: none of these routes exist (a plain 404, as any unknown path)
        from .voice_api import router as voice_router   # the voice role's forwarder to HEMY_VOICE_URL, not edited
        app.include_router(voice_router)
        spoken_fails: dict[tuple[str, str], tuple[int, float]] = {}   # (sid, qid) -> (failures, first seen); memory only

        def _spoken_fail(sid: str, qid: str) -> int:
            now_m = time.monotonic()
            for k in [k for k, (_, t_) in spoken_fails.items() if now_m - t_ > SPOKEN_FAILS_TTL_S]:
                spoken_fails.pop(k, None)
            while len(spoken_fails) >= SPOKEN_FAILS_MAX:
                spoken_fails.pop(next(iter(spoken_fails)))
            n, t_ = spoken_fails.get((sid, qid), (0, now_m))
            spoken_fails[(sid, qid)] = (n + 1, t_)
            return n + 1

        @app.post("/api/lostkey/{sid}/spoken")
        async def lostkey_spoken(sid: str, request: Request):
            """A spoken answer (the voice service's transcript) to the question on screen. It goes the way a typed
            answer goes (screening, then the label job) and is never scored here: the robot screen shows what was
            understood and, on Yes, sends that option to /answer exactly as a tap. Nothing here reads which option
            is right, so the reply and its timing are the same for a right and a wrong option."""
            t0 = time.monotonic()
            b = await _body(request)
            text = b.get("text", "")
            if not isinstance(text, str):
                raise EngineError("bad_text", "Send text as a string.")
            text = text.strip()[:SPOKEN_MAX_CHARS]
            qid = str(b.get("qid") or "")
            h = H()
            e = h.engine
            tw = _two_ways_lk(h, sid, text) if text else None
            if tw:
                return tw
            if text:
                out = await e.answer(sid, qid, None, text, None)
            else:   # silence: no engine call, the same errors and the same wait as an answer
                async with e._lock(sid):
                    s = e._load(sid)
                    cur = s.get("current")
                    if s.get("result"):
                        out = {"next": s["result"]}
                    elif cur and qid == cur["qid"]:
                        out = {"next": {"retry": True}}
                    elif cur and qid and qid == s.get("last_qid"):
                        out = {"next": e._question_payload(s)}
                    else:
                        raise EngineError("stale_question", "This question is no longer open.", 409)
                await e._pad("answer", t0)
            row = h.db.session_get(sid) or {}
            lang = lang_or_en(row.get("lang"))
            st = row.get("state") or {}
            n = (st.get("current") or {}).get("n") or st.get("n")
            nxt = out.get("next") if isinstance(out, dict) else None
            if isinstance(out, dict) and isinstance(out.get("confirm"), dict):
                c = out["confirm"]
                res = {"heard": {"option_id": c["option_id"], "label": c["label"]},
                       "text": t("heard", lang, label=c["label"]), "taps_only": False}
                outcome = "heard"
            elif isinstance(nxt, dict) and nxt.get("retry") is True:
                fails = _spoken_fail(sid, qid)
                taps = fails >= 2
                res = {"heard": None, "text": t("heard_taps" if taps else "heard_none", lang), "taps_only": taps}
                outcome = "taps_only" if taps else "none"
            else:
                res, outcome = out, "ended"
            # staff audit: how many characters, never the words, the option or whether it was right (WAVE2.md 8)
            h.db.audit(iso(h.clock.now()), "voice_answer", sid, row.get("room"),
                       {"n": n, "outcome": outcome, "chars": len(text)})
            return res

        @app.post("/api/lostkey/room-heard")
        async def lostkey_room_heard(request: Request):
            """The room number in a transcript, read by code only: no hotel data, no model, no log line. The robot
            screen asks the guest to confirm it before anything is sent to /api/lostkey/start."""
            b = await _body(request)
            text = b.get("text", "")
            if not isinstance(text, str):
                raise EngineError("bad_text", "Send text as a string.")
            return {"room": parse_spoken_room(text[:SPOKEN_MAX_CHARS], lang_or_en(b.get("lang")))}

    # ------------------------------------------------------------ night call (docs/night/NIGHT-CALL.md)
    async def night_call_on() -> None:
        """HEMY_NIGHT_CALL=off: the night call's routes answer exactly as a route that does not exist (404, before
        the staff token is even looked at)."""
        if not H().settings.night_call:
            raise StarletteHTTPException(404, "Not Found")

    NIGHT_CALL = [Depends(night_call_on)]

    @app.get("/api/lostkey/call/{call_id}", dependencies=NIGHT_CALL)
    async def lostkey_call(call_id: str):
        """The robot screen asks for its call every 2 s while it shows the night-manager screen. The answer depends
        on the night manager's action only (never on why Hemy handed over); every request stamps last_poll."""
        v = nightcall.robot_view(H().engine, call_id)
        if v is None:
            raise EngineError("unknown_call", "No such call.", 404)
        return v

    @app.get("/api/staff/calls", dependencies=NIGHT_CALL + STAFF)
    async def staff_calls():
        h = H()
        return {"calls": nightcall.staff_list(h.engine, h.clock.now(), h.db.attempts())}

    @app.post("/api/staff/call/{call_id}", dependencies=NIGHT_CALL + STAFF)
    async def staff_call(call_id: str, request: Request):
        b = await _body(request)
        h = H()
        return nightcall.act(h.engine, call_id, b.get("action"), b.get("confirm"), h.db.attempts())

    from .open_api import make_router as _open_router; app.include_router(_open_router(STAFF))  # w2 open: WAVE2.md C

    # ------------------------------------------------------------ desk console
    @app.get("/api/desk/stays", dependencies=STAFF)
    async def desk_stays():
        return H().ops.desk_stays()

    @app.post("/api/desk/checkin", dependencies=STAFF)
    async def desk_checkin(request: Request):
        return H().ops.desk_checkin(await _body(request))

    @app.post("/api/desk/event", dependencies=STAFF)
    async def desk_event(request: Request):
        return H().ops.desk_event(await _body(request))

    @app.get("/api/desk/sessions", dependencies=STAFF)
    async def desk_sessions(limit: int = 50):
        h = H()
        labels = h.db.attempts()
        return {"sessions": [h.engine.session_view(r, labels, staff=False) for r in h.db.sessions_recent(limit)]}

    @app.post("/api/desk/attempt", dependencies=STAFF)
    async def desk_attempt(request: Request):
        b = await _body(request)
        h = H()
        sid, kind = str(b.get("sid") or ""), b.get("kind")
        if kind not in ATTEMPT_KINDS:
            raise EngineError("invalid_kind", f"kind must be one of {', '.join(ATTEMPT_KINDS)}.")
        if not h.db.session_get(sid):
            raise EngineError("unknown_session", "No such session.", 404)
        part = str(b.get("participant")).strip()[:12] if b.get("participant") else None
        h.db.attempt_set(sid, kind, part, iso(h.clock.now()))
        return {"ok": True}

    # ------------------------------------------------------------ staff
    @app.get("/api/staff/report", dependencies=STAFF)
    async def staff_report(night: str | None = None):
        h = H()
        now = h.clock.now()
        night = night or hotel_night(now).isoformat()
        labels = h.db.attempts()
        rows = h.db.sessions_for_night(night)
        sessions = [h.engine.session_view(r, labels, staff=True) for r in rows]
        nm_keys = 0
        if h.settings.night_call:   # a key the night manager released: the session's outcome stays HUMAN
            released = nightcall.released_by_sid(h.engine, night)
            for s in sessions:
                s["released"] = released.get(s["sid"])
            nm_keys = nightcall.keys_released(h.engine, night)
        hs = h.engine.hotel_state(night, now)
        counters = {"rooms": h.db.counters_for_night(night), "failed_tonight": hs["failed"],
                    "locked": hs["blocked"], "reset_at": hs.get("reset_at"), "sessions_tonight": len(rows),
                    # night pass: HEMY_HOTEL_LOCK and, in mode alert, the end of the running pause
                    "lock_mode": hs["mode"], "paused_until": hs["paused_until"], "stopped": hs["stopped"]}
        outbox = [{"id": o["id"], "ts": o["ts"], "kind": o["kind"], "room": o["room"], "to": o["to_addr"],
                   "text": o["text"], "status": o["status"]} for o in h.db.outbox()]
        flags = [{"ts": f["ts"], "room": f["room"], "kind": f["kind"], "stay_id": f["stay_id"]} for f in h.db.flags()]
        key = "|".join(f"{s['sid']}:{s['outcome']}:{s['label']}" for s in sessions) + f"|{night}"
        if nm_keys:
            key += f"|nm{nm_keys}"
        noticed = {o["sid"] for o in h.db.outbox(500) if o.get("kind") == "was_this_you"}
        summary = ReportInput({"room": mask_room(s["room"]), "outcome": s["outcome"] or "open",
                               "n_questions": s["n_questions"], "labels": [x["result"] for x in s["trace"] if not x.get("remark")],
                               "caps": s["caps"], "label": s["label"],
                               "notice": s["sid"] in noticed}   # night pass: every key sends a "Was this you?" notice
                              for s in sessions)
        summary.night_manager_keys = nm_keys   # night call: a number only (no room, no name, no time)
        report_by = "apertus"
        if h._report[0] != key:
            # Apertus writes the morning report in the background (the llama server has one slot: the report
            # must never hold up a guest at the kiosk). Until it is ready, code writes a plain summary.
            due = h._report_at == 0.0 or time.monotonic() - h._report_at >= REPORT_EVERY_S
            if due and (h._report_task is None or h._report_task.done()):
                h._report_at = time.monotonic()

                async def _write(k=key, sm=summary):
                    for _ in range(60):
                        if h.engine.active_calls == 0:
                            break
                        await asyncio.sleep(1)
                    txt = await h.engine._porter("report", None, "morning_report", sm, "en",
                                                 validate=lambda r: isinstance(r, str) and r.strip() != "")
                    h._report = (k, nightcall.report_with_count(txt.strip(), sm.night_manager_keys))
                h._report_task = asyncio.create_task(_write())
            report_text = await ReplayPorter().morning_report(summary, "en")
            report_by = "code (Apertus is writing the report)" if h.mode == "live" else "code"
        else:
            report_text = h._report[1]
        out = {"hotel_night": night, "sessions": sessions, "counters": counters, "outbox": outbox, "flags": flags,
               "locked": hs["blocked"], "report_text": report_text, "report_by": report_by,
               "calibration": calibration(h, labels), "alerts": h.db.alerts_for_night(night)}
        if h.settings.night_call:
            out["night_manager_keys"] = nm_keys
        return out

    read_by_build = _names_read_by_this_build()

    @app.get("/api/staff/settings", dependencies=STAFF)
    async def staff_settings():
        """The active value of every setting of the night pass (config.PASS_SETTINGS), and the names (never the
        values) of HEMY_* variables in the server's environment that this build does not read (a typo)."""
        h = H()
        vals = h.settings.pass_values()
        out = [{"name": n, "value": vals.get(n, ""), "default": sp.default, "old": sp.old, "meaning": sp.meaning,
                "changed": vals.get(n, "") != sp.default} for n, sp in config.PASS_SETTINGS.items()]
        not_read = sorted(k for k in os.environ if k.startswith("HEMY_") and k not in read_by_build
                          and k not in config.PASS_SETTINGS)
        return {"settings": out, "not_read": not_read}

    def calibration(h: Hemy, labels: dict) -> dict:
        """Recall of attempts labelled 'genuine' at the desk, per family (all nights): to calibrate p_guest."""
        fam: dict[str, dict] = {}
        priors: dict[str, list[float]] = {}
        for t in h.bank.templates.values():
            priors.setdefault(t.family, []).append(t.p_guest)
        for r in h.db.sessions_recent(2000):
            if (labels.get(r["sid"]) or {}).get("kind") != "genuine" or not r.get("known"):
                continue
            for x in r.get("trace") or []:
                if x.get("remark"):     # a typed remark scored as an answer (HEMY_REMARKS) is no answer to a question
                    continue
                d = fam.setdefault(x["family"], {"n": 0, "right": 0, "wrong": 0, "dont_know": 0})
                d["n"] += 1
                d[x["result"]] = d.get(x["result"], 0) + 1
        for f, d in fam.items():
            answered = d["right"] + d["wrong"]
            d["recall"] = round(d["right"] / answered, 3) if answered else None
            d["p_guest_prior"] = round(sum(priors.get(f, [0])) / max(1, len(priors.get(f, []))), 3)
        return fam

    @app.post("/api/staff/reset", dependencies=STAFF)
    async def staff_reset(request: Request):
        b = await _body(request)
        h = H()
        now = h.clock.now()
        night = hotel_night(now).isoformat()
        room = str(b.get("room")).strip() if b.get("room") else None
        if room:
            h.db.reset_room(room, night)
            if b.get("templates"):   # demo helper: questions of the room's current stay can be asked again
                st = h.hotel.fresh().in_house_by_room(room)
                if st:
                    h.db.clear_used(st["stay_id"])   # (also its parked questions)
            if b.get("key"):
                h.db.key_clear(room)
            walkins = 0
        else:
            h.db.night_reset(night, iso(now))       # failed count, stop, pause and the rooms' tries
            walkins = h.ops.clear_unconfirmed_walkins()
        h.db.audit(iso(now), "staff_reset", None, room, {"templates": bool(b.get("templates")), "walkins": walkins})
        return {"ok": True}

    @app.post("/api/staff/clock", dependencies=STAFF)
    async def staff_clock(request: Request):
        b = await _body(request)
        h = H()
        if isinstance(b.get("at"), str) and b["at"].count(":") == 1:   # convenience: {"at": "23:30"} -> offset
            try:
                hh, mm = (int(x) for x in b["at"].split(":"))
                real = datetime.now(config.TZ)
                target = real.replace(hour=hh, minute=mm, second=0, microsecond=0)
            except ValueError:
                raise EngineError("invalid_offset", "at must be a time like 23:30.")
            if target < real - timedelta(hours=12):
                target += timedelta(days=1)
            off = round((target - real).total_seconds() / 60)
        else:
            try:
                off = int(b.get("offset_minutes"))
            except (TypeError, ValueError, OverflowError):
                raise EngineError("invalid_offset", "offset_minutes must be an integer.")
        off = max(-7 * 24 * 60, min(7 * 24 * 60, off))
        h.clock.offset_min = off
        h.db.meta_set("clock_offset_min", off)
        h.db.audit(iso(h.clock.now()), "clock", None, None, {"offset_minutes": off})
        return h.clock.snapshot()

    # ------------------------------------------------------------ door (phone page)
    @app.get("/api/door/{room}")
    async def door(room: str):
        h = H()
        k = h.db.key_get(room)
        now = h.clock.now()
        until = config.parse_ts(k["valid_until"]) if k else None
        if until and until > now:
            # No login here (a phone at the door): only open or locked. The end time is given only when it is the
            # public 07:00 of a night key; any other end (a key until checkout, or a night key cut at the departure
            # morning's 11:00) would tell the departure day, a lost-key answer.
            end = night_key_end(k["valid_until"])
            return {"room": room, "state": "open", "valid_until": end, "until_checkout": end is None}
        return {"room": room, "state": "locked", "valid_until": None}

    return app


app = create_app()
