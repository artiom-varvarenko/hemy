"""The night call: what happens when Hemy cannot decide (docs/night/NIGHT-CALL.md, the binding interface; what was
built and measured is in docs/night/NIGHT-CALL-BUILD.md). Setting HEMY_NIGHT_CALL (on by default; off gives the
behaviour before the night pass, and every route of this file answers 404).

A session that ends HUMAN, or a hand-over the robot screen asks for, opens a call (LostKeyEngine.open_call). The guest
waits at Hemy; the night manager, on call with a phone, sees the call on /staff and either releases a key until 07:00
or comes in person. Nothing here needs anything from the guest.

  robot screen (no token; the call id is the secret)   robot_view(): {"state", "key", "wait_s"}; every poll stamps
                                                        last_poll, which is how staff know the guest is still there
  staff (token)                                         staff_list(), act()

What the robot screen gets never depends on why Hemy handed over: only the night manager's action changes it. The key
the night manager releases takes the code path of a key until 07:00 (LostKeyEngine._write_key: the same validity
rule, key record, key_issued event, "Was this you?" notice and breakfast flag) plus the audit line staff_release. The
session's own outcome stays HUMAN, and no counter or limit changes: the evaluation counts what code decided.
"""
from __future__ import annotations

import re
from datetime import datetime
from typing import Any

from . import config
from .config import hotel_night, iso, parse_ts
from .engine import EngineError, night_manager_keys_line

STATES = ("calling", "seen", "key", "coming")
OPEN = ("calling", "seen")            # not decided yet
ACTIONS = ("seen", "key", "coming")
MISSED_AFTER_S = 600                  # an undecided call older than this is shown to staff as "missed"
PRESENT_S = 10                        # the guest is at Hemy when the robot screen asked within this many seconds
_ID = re.compile(r"[A-Za-z0-9_-]{16,64}")
STAFF_KEY_PREFIX = "call:"            # keys, outbox and flags rows of a released key carry "call:<id>", never a sid


def _call(engine: Any, call_id: Any) -> dict | None:
    return engine.db.call_get(call_id) if isinstance(call_id, str) and _ID.fullmatch(call_id) else None


def _present(c: dict, now: datetime) -> bool:
    lp = parse_ts(c.get("last_poll"))
    return lp is not None and abs((now - lp).total_seconds()) <= PRESENT_S


def _stay(engine: Any, c: dict) -> dict | None:
    """The in-house stay of the call's room, and only if it is the stay the call was opened for (a call opened for a
    room nobody lived in never gets a stay later, when someone checks in there)."""
    if not c.get("room") or not c.get("stay_id"):
        return None
    st = engine.hotel.fresh().in_house_by_room(c["room"])
    return st if st and st.get("stay_id") == c["stay_id"] else None


def _key_tonight(engine: Any, room: str | None, night: str) -> dict | None:
    if not room:
        return None
    kt = engine.key_tonight(room, night)
    if not kt:
        return None
    k = engine.db.key_get(room) or {}
    return dict(kt, by="night_manager" if str(k.get("sid") or "").startswith(STAFF_KEY_PREFIX) else "hemy")


def robot_view(engine: Any, call_id: Any) -> dict | None:
    """GET /api/lostkey/call/<id>: the state and, once released, the key. Stamps last_poll. None: no such call."""
    if not (isinstance(call_id, str) and _ID.fullmatch(call_id)):
        return None
    c = engine.db.call_poll(call_id, iso(engine.clock.now()))
    if not c:
        return None
    key = {"room": c["room"], "valid_until": c["key_until"]} if c["state"] == "key" and c.get("key_until") else None
    return {"state": c["state"] if c["state"] in STATES else "calling", "key": key,
            "wait_s": int(engine.night_call_wait_s)}


def _answered(engine: Any, c: dict) -> int:
    """How many questions of the call's session were answered ("I don't know" counts; remarks do not)."""
    row = engine.db.session_get(c["sid"]) if c.get("sid") else None
    trace = ((row or {}).get("state") or {}).get("trace") or []
    return sum(1 for x in trace if not x.get("remark"))


def _key_needs_answer(engine: Any, c: dict) -> bool:
    """HEMY_HANDOVER_KEY=answered (fixer, verifier finding 1): no key from a call unless its session answered at
    least one question and was ended by code. A stranger typed an occupied room number, tapped "talk to a person"
    at once, and the card offered 'Release key until 07:00' with the real guest's name. A session that went through
    its questions and ended with the night manager (also all "I don't know") keeps the button. "any": as before."""
    if config.setting("HEMY_HANDOVER_KEY") != "answered":
        return False
    row = engine.db.session_get(c["sid"]) if c.get("sid") else None
    st = (row or {}).get("state") or {}
    return not (st.get("result") or {}).get("outcome") or _answered(engine, c) == 0


def staff_view(engine: Any, c: dict, now: datetime, labels: dict | None = None) -> dict:
    """One call as /staff shows it (GET /api/staff/calls): never the guest's answers, as the session view."""
    created = parse_ts(c.get("created"))
    age = int((now - created).total_seconds()) if created else 0
    stored = c.get("state") or "calling"
    undecided = stored in OPEN
    missed = undecided and age > MISSED_AFTER_S
    stay = _stay(engine, c)
    present = _present(c, now)
    night = hotel_night(now).isoformat()
    room = c.get("room")
    g = ((stay or {}).get("guests") or [{}])[0]
    v = {"id": c["id"], "created": c.get("created"), "age_s": max(0, age), "state": "missed" if missed else stored,
         "open": undecided and not missed, "reason": c.get("reason"), "room": room, "known": stay is not None,
         "name": g.get("first") if stay else None, "participant": (stay or {}).get("participant"),
         "lang": c.get("lang"), "sid": c.get("sid"),
         "outcome": None, "score_bits": None, "n_questions": None, "trace": [], "caps": [],
         "tries_tonight": int(engine.db.counter(room, night)["sessions"]) if room else 0,
         "key_tonight": _key_tonight(engine, room, night),
         "guest_present": present, "last_poll": c.get("last_poll"),
         "can_key": stay is not None and undecided and present and not _key_needs_answer(engine, c),
         "answered": _answered(engine, c), "no_answer": _key_needs_answer(engine, c),
         "decided_at": c.get("decided_at"), "key_until": c.get("key_until")}
    row = engine.db.session_get(c["sid"]) if c.get("sid") else None
    if row:
        s = engine.session_view(row, labels, staff=True)
        v.update({k: s.get(k) for k in ("outcome", "score_bits", "n_questions", "trace", "caps")})
    return v


def staff_list(engine: Any, now: datetime, labels: dict | None = None) -> list[dict]:
    """The calls of this hotel night: open ones first, newest first."""
    rows = engine.db.calls_for_night(hotel_night(now).isoformat())   # newest first
    views = [staff_view(engine, c, now, labels) for c in rows]
    views.sort(key=lambda v: not v["open"])                           # stable: newest first within each group
    return views


def released_by_sid(engine: Any, night: str) -> dict[str, dict]:
    """The keys the night manager released tonight, by the session of their call (the staff view's "released")."""
    return {c["sid"]: {"by": "staff", "at": c.get("decided_at"), "until": c.get("key_until")}
            for c in engine.db.calls_for_night(night) if c.get("state") == "key" and c.get("sid")}


def keys_released(engine: Any, night: str) -> int:
    """How many keys the night manager released in this hotel night (the morning report gets this number only)."""
    return sum(1 for c in engine.db.calls_for_night(night) if c.get("state") == "key")


def report_with_count(text: str, n: int) -> str:
    """A morning report written by the porter, with the line of the night manager's keys added by code when the
    porter's text does not have it (porter.py reads the list only; ReportInput carries the number)."""
    line = night_manager_keys_line(int(n or 0))
    return text if not line or line in text else (text + "\n" + line if text else line)


def _changed(engine: Any, c: dict, state: str, now: datetime) -> None:
    engine.events.publish("call", {"id": c["id"], "state": state, "room": c.get("room"), "reason": c.get("reason"),
                                   "at": iso(now)})


def act(engine: Any, call_id: Any, action: Any, confirm: Any, labels: dict | None = None) -> dict:
    """POST /api/staff/call/<id> {"action": "seen" | "key" | "coming", "confirm": bool}. Returns the staff view.
    Refusals: 409 already_decided, no_stay, guest_left, no_answer, key_exists (key only). No await in here: the check and the
    change cannot interleave with another request, and the state change itself is conditional (store.call_move)."""
    if action not in ACTIONS:
        raise EngineError("invalid_action", "action must be seen, key or coming.", 400)
    c = _call(engine, call_id)
    if not c:
        raise EngineError("unknown_call", "No such call.", 404)
    now = engine.clock.now()
    cid, st, room = c["id"], c.get("state"), c.get("room")
    if action == "seen":
        if st == "calling":
            if engine.db.call_move(cid, "seen", ("calling",)):
                engine.db.audit(iso(now), "call_seen", c.get("sid"), room, {"call": cid})
                _changed(engine, c, "seen", now)
        elif st != "seen":
            raise EngineError("already_decided", "The manager has already decided this call.", 409)
    elif action == "coming":
        if st in OPEN:
            if not engine.db.call_move(cid, "coming", OPEN, decided_at=iso(now)):
                raise EngineError("already_decided", "The manager has already decided this call.", 409)
            engine.db.audit(iso(now), "call_coming", c.get("sid"), room, {"call": cid})
            _changed(engine, c, "coming", now)
        elif st != "coming":
            raise EngineError("already_decided", "The manager has already decided this call.", 409)
    else:   # key
        if st not in OPEN:
            raise EngineError("already_decided", "This call is already decided: no second key from it.", 409)
        stay = _stay(engine, c)
        if not stay:
            raise EngineError("no_stay", "No guest is in house for this room: please go to the guest.", 409)
        if not _present(c, now):
            raise EngineError("guest_left", "The guest is no longer at Hemy: no key was released.", 409)
        if _key_needs_answer(engine, c):
            raise EngineError("no_answer", "Nobody answered a question in this session: please go to the guest.", 409)
        night = hotel_night(now).isoformat()
        kt = engine.key_tonight(room, night)
        if kt and confirm is not True:
            raise EngineError("key_exists", f"A key was already issued for this room tonight at "
                              f"{str(kt.get('issued_at') or '')[11:16]}. Send confirm: true to release another.", 409)
        dep = datetime.fromisoformat(stay["departure"]).date()
        until = iso(config.limited_key_until(now, dep))   # the rule of a key until 07:00 (never past checkout)
        if not engine.db.call_move(cid, "key", OPEN, decided_at=iso(now), key_until=until):
            raise EngineError("already_decided", "This call is already decided: no second key from it.", 409)
        engine._write_key(room, until, "LIMITED", STAFF_KEY_PREFIX + cid, stay, c.get("lang") or "en", now,
                          notice=True, by="staff")
        engine.db.audit(iso(now), "staff_release", c.get("sid"), room,
                        {"call": cid, "until": until, "reason": c.get("reason"), "confirm": confirm is True,
                         "key_before": kt})
        _changed(engine, c, "key", now)
    return staff_view(engine, engine.db.call_get(cid), now, labels)
