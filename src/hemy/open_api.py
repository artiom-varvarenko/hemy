"""WAVE2.md C: the routes of the open question in shadow mode.

Mounted by api.create_app() with one line: app.include_router(make_router(STAFF)). HEMY_OPEN_ANSWERS is read once,
when the app is built: off (the default) gives an empty router, so every route below answers as a route that does
not exist (plain 404). shadow: the routes below; nothing in them reads or writes the score, the outcome, the key,
the night call, the audit table or the event stream.
"""
from __future__ import annotations

import re
from datetime import date
from typing import Any

from fastapi import APIRouter, Request

from . import config
from .open_answers import OpenAnswers

_NIGHT_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def enabled() -> bool:
    return "HEMY_OPEN_ANSWERS" in config.PASS_SETTINGS and config.setting("HEMY_OPEN_ANSWERS") == "shadow"


def make_router(staff_deps: list) -> APIRouter:
    router = APIRouter()
    if not enabled():
        return router
    def svc(request: Request) -> OpenAnswers:
        s = getattr(request.app.state, "open_answers", None)
        if s is None:   # built on first use (tests may put one with a stub reader there first)
            s = request.app.state.open_answers = OpenAnswers(request.app.state.hemy())
        return s

    async def body(request: Request) -> dict:
        from .api import _body   # the strict JSON body reader every other route uses
        return await _body(request)

    @router.post("/api/lostkey/{sid}/open")
    async def lostkey_open(sid: str, request: Request):
        await body(request)
        return svc(request).ask(sid)

    @router.post("/api/lostkey/{sid}/open-answer")
    async def lostkey_open_answer(sid: str, request: Request):
        b = await body(request)
        return await svc(request).answer(sid, b.get("oid"), b.get("text", ""), b.get("via"))

    @router.get("/api/staff/open-answers", dependencies=staff_deps)
    async def staff_open_answers(request: Request, night: str | None = None):
        from .engine import EngineError
        s = svc(request)
        if night is None:
            night = s.h.clock.hotel_night().isoformat()
        elif not (isinstance(night, str) and _NIGHT_RE.match(night)):
            raise EngineError("bad_night", "night must be YYYY-MM-DD.", 400)
        else:
            try:
                date.fromisoformat(night)
            except ValueError:
                raise EngineError("bad_night", "night must be YYYY-MM-DD.", 400)
        return {"night": night, "rows": s.staff_rows(night)}

    return router


def service(app: Any) -> OpenAnswers | None:
    """The app's open-answer service once a route has used it (tests, tools)."""
    return getattr(app.state, "open_answers", None)
