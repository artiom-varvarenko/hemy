"""Hardening after the review stage (docs/HARDENING.md): one test per security or privacy fix.

Staff token and public events, guarded writes, facts from unverified guest routes, guest text and ids out of
the logs, what Apertus is told, what the door and the search show, and a few robustness fixes.
"""
from __future__ import annotations

import asyncio
import json
import logging
import random

import pytest
from fastapi.testclient import TestClient

from hemy import config
from hemy.engine import SCHEDULE_TEMPLATES, ReplayPorter
from hemy.events import EventBus, public_view
from test_engine import desk_guest, hemy, make_app, run_session, true_option

TOKEN = "test-staff-token-1234"
STAFF = {"X-Hemy-Staff": TOKEN}


@pytest.fixture
def app(tmp_path):
    return make_app(tmp_path, staff_token=TOKEN)


@pytest.fixture
def client(app):
    with TestClient(app) as c:
        yield c


@pytest.fixture
def staff(app):
    """A client that sends the staff token with every call (the desk laptop)."""
    with TestClient(app, headers=STAFF) as c:
        yield c


def kiosk_checkin(client, app):
    """A whole kiosk check-in of a booked guest. Returns (cid, room)."""
    b = next(s for s in hemy(app).hotel.stays if s["status"] == "booked")
    cid = client.post("/api/checkin/start", json={"booking_ref": b["booking_ref"], "lang": "en"}).json()["cid"]
    doc = client.post(f"/api/checkin/{cid}/document", json={"kind": "passport"}).json()["fields"]
    reg = {"surname": doc["surname"], "given_names": doc["given_names"]}
    r = client.post(f"/api/checkin/{cid}/confirm", json={"registration": reg, "notice_ack": True})
    assert r.status_code == 200, r.text
    return cid, r.json()["room"]


# ====================================================================== 1. the staff token
def test_staff_routes_need_the_token(client, staff):
    calls = [("GET", "/api/desk/stays", None), ("GET", "/api/desk/sessions", None), ("GET", "/api/staff/report", None),
             ("POST", "/api/desk/checkin", {"first": "Mara", "participant": "P01"}),
             ("POST", "/api/desk/event", {"type": "minibar", "room": "101", "item": "Rivella"}),
             ("POST", "/api/desk/attempt", {"sid": "x", "kind": "genuine"}),
             ("POST", "/api/staff/reset", {}), ("POST", "/api/staff/clock", {"offset_minutes": 60})]
    for method, path, body in calls:
        r = client.request(method, path, json=body)
        assert r.status_code == 401 and r.json()["error"] == "staff_only", (path, r.text)
        assert client.request(method, path, json=body, headers={"X-Hemy-Staff": "wrong-token-0000"}).status_code == 401
    assert client.get("/api/clock").json()["offset_minutes"] == 30          # the clock call above changed nothing
    assert staff.get("/api/desk/stays").status_code == 200
    assert staff.get("/api/staff/report").status_code == 200
    assert client.get("/api/staff/report", headers={"Authorization": f"Bearer {TOKEN}"}).status_code == 200
    h = client.get("/api/health").json()
    assert h["ok"] is True and h["staff_auth"] is True                      # guest routes stay open
    for p in ("/", "/privacy", "/door/214"):
        assert client.get(p).status_code == 200


def test_staff_pages_login_by_link_and_by_form(app):
    with TestClient(app) as c:
        for p in ("/desk", "/staff", "/audience"):
            r = c.get(p)
            assert r.status_code == 401 and "Staff only" in r.text and TOKEN not in r.text
        r = c.get("/staff?key=wrong-token-0000", follow_redirects=False)       # a wrong key sets nothing
        assert r.status_code == 303 and r.headers["location"] == "/staff" and "set-cookie" not in r.headers
        r = c.get(f"/audience?key={TOKEN}&sealed=0", follow_redirects=False)
        assert r.status_code == 303 and r.headers["location"] == "/audience?sealed=0"   # the key leaves the address
        cookie = r.headers["set-cookie"]
        assert cookie.startswith("hemy_staff_80=") and "HttpOnly" in cookie and "SameSite=strict" in cookie
        for p in ("/desk", "/staff", "/audience"):                              # the cookie now opens every staff page
            assert c.get(p).status_code == 200
        assert c.get("/api/staff/report").status_code == 200
        assert c.get("/api/desk/stays").status_code == 200
    with TestClient(app) as c:
        bad = c.post("/staff-login", content="key=nope&next=/desk", headers={"content-type": "application/x-www-form-urlencoded"})
        assert bad.status_code == 401 and "not right" in bad.text
        ok = c.post("/staff-login", content=f"key={TOKEN}&next=//evil.example/x",
                    headers={"content-type": "application/x-www-form-urlencoded"}, follow_redirects=False)
        assert ok.status_code == 303 and ok.headers["location"] == "/staff"     # never an open redirect
        assert c.get("/desk").status_code == 200


def test_no_api_docs(client):
    for p in ("/api/docs", "/api/openapi.json", "/docs", "/openapi.json", "/redoc"):
        assert client.get(p).status_code == 404


def test_staff_token_from_the_environment(tmp_path, monkeypatch):
    monkeypatch.delenv("HEMY_STAFF_TOKEN", raising=False)
    tok = config.resolve_staff_token(tmp_path / "st")
    f = tmp_path / "st" / "staff.token"
    assert len(tok) >= 16 and f.read_text().strip() == tok and (f.stat().st_mode & 0o777) == 0o600
    assert config.resolve_staff_token(tmp_path / "st") == tok                  # generated once, then kept
    assert config.resolve_staff_token(tmp_path / "st", env="a-chosen-token") == "a-chosen-token"
    assert config.resolve_staff_token(tmp_path / "st", env="off") is None
    with pytest.raises(ValueError):
        config.resolve_staff_token(tmp_path / "st", env="short")
    monkeypatch.setenv("HEMY_STATE", str(tmp_path / "st2"))
    monkeypatch.setenv("HEMY_DATA", str(tmp_path / "hotel"))
    s = config.Settings.from_env()                                             # a server from the environment: a token
    assert s.staff_token and (tmp_path / "st2" / "staff.token").exists()


# ====================================================================== 1b. events without the token
def test_events_without_the_token_carry_no_evidence(app, client, staff):
    room = desk_guest(staff)
    sid = staff.post("/api/lostkey/start", json={"room": room, "lang": "en"}).json()["sid"]
    q = client.get(f"/api/lostkey/{sid}/question").json()
    client.post(f"/api/lostkey/{sid}/answer", json={"qid": q["qid"], "option_id": true_option(app, sid)})
    # mid-session: a client without the token learns nothing (no sid to hijack, no right/wrong, no score)
    pub = client.get("/api/events/recent?limit=200").json()["events"]
    assert pub == []
    full = staff.get("/api/events/recent?limit=200").json()["events"]
    names = [e["event"] for e in full]
    assert "session_started" in names and "question" in names and "evidence" in names
    ev = next(e["data"] for e in full if e["event"] == "evidence")
    assert ev["sid"] == sid and ev["result"] == "right" and "score_bits" in ev
    # finish the session with true answers: a key is issued
    q = client.get(f"/api/lostkey/{sid}/question").json()
    while not q.get("done"):
        q = client.post(f"/api/lostkey/{sid}/answer", json={"qid": q["qid"], "option_id": true_option(app, sid)}).json()["next"]
    assert q["outcome"] in ("FULL", "LIMITED")
    pub = client.get("/api/events/recent?limit=200").json()["events"]
    assert [e["event"] for e in pub] == ["key_issued"]
    text = json.dumps(pub)
    for word in (sid, "score", "delta", "trace", "family", "result", "outcome", "question"):
        assert word not in text, word
    d = pub[0]["data"]
    assert set(d) == {"room", "valid_until", "until_checkout"} and d["room"] == room
    if q["outcome"] == "FULL":   # the end of a full key is the departure day: an answer, so it is not sent
        assert d["valid_until"] is None and d["until_checkout"] is True
    door = client.get(f"/api/door/{room}").json()
    assert door["state"] == "open" and "outcome" not in door and door["valid_until"] == d["valid_until"]


def test_public_view_of_each_event():
    full = {"session_started": {"sid": "s", "room_masked": "2••", "lang": "de", "n_max": 6},
            "question": {"sid": "s", "n": 1, "max": 6, "family": "requests", "text": "For what time did you order a taxi?"},
            "evidence": {"sid": "s", "n": 1, "family": "bar", "result": "wrong", "delta_bits": -2.4, "score_bits": -2.4},
            "decision": {"sid": "s", "outcome": "HUMAN", "score_bits": -4.4, "caps": [], "trace": []},
            "checkin": {"room": "214", "via": "desk"}, "notice": {"room": "214", "kind": "was_this_you", "to": "l•••@x"},
            "porter": {"sid": "s", "job": "choose", "ms": 900, "ok": True},
            "handover": {"sid": "s", "room": "214", "lang": "de", "at": "2026-12-04T23:30:00+01:00", "reason": "decision"}}
    for name, data in full.items():
        assert public_view(name, data) is None, name
    assert public_view("key_issued", {"room": "214", "valid_until": "2026-12-06T11:00:00+01:00", "outcome": "FULL"}) == \
        {"room": "214", "valid_until": None, "until_checkout": True}
    assert public_view("key_issued", {"room": "214", "valid_until": "2026-12-05T07:00:00+01:00", "outcome": "LIMITED"}) == \
        {"room": "214", "valid_until": "2026-12-05T07:00:00+01:00", "until_checkout": False}


def test_stream_public_and_staff_views():
    async def run():
        bus = EventBus()
        pub, stf = bus.sse(ping_s=0.2), bus.sse(ping_s=0.2, staff=True)
        tp, ts = asyncio.ensure_future(pub.__anext__()), asyncio.ensure_future(stf.__anext__())
        await asyncio.sleep(0.01)
        bus.publish("evidence", {"sid": "abc", "result": "right", "score_bits": 2.2})
        bus.publish("key_issued", {"room": "214", "valid_until": "2026-12-06T11:00:00+01:00", "outcome": "FULL"})
        first_staff, first_pub = await ts, await tp
        await pub.aclose()
        await stf.aclose()
        return first_staff, first_pub
    first_staff, first_pub = asyncio.run(run())
    assert first_staff["event"] == "evidence" and "abc" in first_staff["data"] and "id" in first_staff
    assert first_pub["event"] == "key_issued" and "id" not in first_pub      # the evidence event never arrives
    assert json.loads(first_pub["data"]) == {"room": "214", "valid_until": None, "until_checkout": True}


# ====================================================================== 1c. writes: JSON only, same origin only
def test_writes_refuse_other_origins_and_forms(app, staff):
    before = staff.get("/api/clock").json()["offset_minutes"]
    # a plain HTML form on another site (text/plain body that happens to be JSON)
    r = staff.post("/api/staff/clock", content='{"offset_minutes": 77}', headers={"content-type": "text/plain"})
    assert r.status_code == 415 and r.json()["error"] == "json_only"
    r = staff.post("/api/staff/clock", content="offset_minutes=77", headers={"content-type": "application/x-www-form-urlencoded"})
    assert r.status_code == 415
    # a script on another origin (or on another port of this host)
    for origin in ("http://evil.example", "http://testserver:8080", "null"):
        r = staff.post("/api/staff/clock", json={"offset_minutes": 77}, headers={"Origin": origin})
        assert r.status_code == 403 and r.json()["error"] == "cross_origin", origin
        assert staff.post("/api/staff/reset", headers={"Origin": origin}).status_code == 403      # empty body too
        assert staff.post("/api/lostkey/start", json={"room": "101"}, headers={"Origin": origin}).status_code == 403
    assert staff.get("/api/clock").json()["offset_minutes"] == before
    # the pages' own calls: same origin, JSON
    assert staff.post("/api/staff/clock", json={"offset_minutes": before}, headers={"Origin": "http://testserver"}).status_code == 200
    assert staff.post("/api/staff/reset").status_code == 200                   # no body, no origin (scripts, curl)
    # a route of the voice role (added here as a stand-in) may take audio; another origin is refused there too
    async def turn():
        return {"ok": True}
    app.post("/api/voice/turn")(turn)
    audio = {"content-type": "audio/L16; rate=16000"}
    assert staff.post("/api/voice/turn", content=b"\x00\x01", headers=audio).status_code == 200
    assert staff.post("/api/voice/turn", content=b"\x00\x01", headers={**audio, "origin": "http://evil.example"}).status_code == 403


# ====================================================================== 2. facts from unverified guest routes
def test_requests_typed_at_the_kiosk_are_not_evidence(app, client, staff):
    room = desk_guest(staff, rich=False)                                       # a guest with no logged event
    h = hemy(app)
    stay = h.hotel.in_house_by_room(room)
    n0 = len(h.hotel.fresh().logs["requests"])     # rows this test writes (the room may hold an earlier stay's rows)
    for kind, detail in (("wake_up", "05:45"), ("taxi", "04:50 airport"), ("table_booking", "19:30"),
                         ("spa_booking", "09:00"), ("late_checkout", "13:00")):
        r = client.post("/api/assistant/request", json={"room": room, "kind": kind, "detail": detail, "lang": "en"})
        assert r.status_code == 200 and r.json()["ok"] is True
        assert "reception will confirm" in r.json()["confirmation"]
    a = client.post("/api/assistant/ask", json={"text": "When is breakfast?", "lang": "en", "room": room, "context": "checkin"})
    assert a.status_code == 200 and a.json()["logged"] is False
    logs = h.hotel.fresh().logs_for(stay)
    assert logs["requests"] == [] and logs["hemy_checkin"] == [] and h.hotel.event_count(stay) == 0
    kept = [x for x in h.hotel.logs["requests"][n0:] if x["room"] == room]       # the reception still sees them
    assert len(kept) == 5 and all(x["verified"] is False and x["via"] == "lobby" for x in kept)
    assert h.hotel.logs["hemy_checkin"] == [] or all(x["room"] != room for x in h.hotel.logs["hemy_checkin"])
    # no lost-key question is built from them
    asked = []
    for _ in range(2):
        sid = client.post("/api/lostkey/start", json={"room": room, "lang": "en"}).json()["sid"]
        q = client.get(f"/api/lostkey/{sid}/question").json()
        while not q.get("done"):
            asked.append(h.db.session_get(sid)["state"]["current"]["tid"])
            q = client.post(f"/api/lostkey/{sid}/answer", json={"qid": q["qid"], "option_id": "dk"}).json()["next"]
    assert asked and not any(h.bank.templates[t].family in ("requests", "hemy") for t in asked), asked
    # the same requests logged at the desk are evidence
    assert staff.post("/api/desk/event", json={"type": "request", "room": room, "kind": "wake_up", "detail": "05:45"}).status_code == 200
    assert [x["kind"] for x in h.hotel.fresh().logs_for(stay)["requests"]] == ["wake_up"]


def test_kiosk_checkin_proves_only_its_own_room(app, client, staff):
    other = desk_guest(staff, rich=False)
    cid, room = kiosk_checkin(client, app)
    h = hemy(app)
    mine, theirs = h.hotel.in_house_by_room(room), h.hotel.in_house_by_room(other)
    r = client.post("/api/assistant/request", json={"room": room, "kind": "wake_up", "detail": "06:30", "lang": "en", "cid": cid})
    assert r.status_code == 200 and "reception will confirm" not in r.json()["confirmation"]
    assert [x["kind"] for x in h.hotel.fresh().logs_for(mine)["requests"]] == ["wake_up"]
    # my cid proves my room, not somebody else's; a made-up or unfinished cid proves nothing
    client.post("/api/assistant/request", json={"room": other, "kind": "taxi", "detail": "07:00", "lang": "en", "cid": cid})
    client.post("/api/assistant/request", json={"room": other, "kind": "taxi", "detail": "07:30", "lang": "en", "cid": "made-up"})
    assert client.post("/api/assistant/ask", json={"text": "Wifi?", "lang": "en", "room": other, "context": "checkin",
                                                   "cid": cid}).json()["logged"] is False
    assert h.hotel.fresh().logs_for(theirs) == {k: [] for k in ("pos", "minibar", "requests", "hemy_checkin")}
    b = next(s for s in h.hotel.stays if s["status"] == "booked")
    cid2 = client.post("/api/checkin/start", json={"booking_ref": b["booking_ref"]}).json()["cid"]
    client.post("/api/assistant/request", json={"room": room, "kind": "taxi", "detail": "08:00", "lang": "en", "cid": cid2})
    assert [x["kind"] for x in h.hotel.fresh().logs_for(mine)["requests"]] == ["wake_up"]
    # the proof ends 30 minutes after the check-in
    h.clock.offset_min += 31
    client.post("/api/assistant/request", json={"room": room, "kind": "taxi", "detail": "09:00", "lang": "en", "cid": cid})
    assert [x["kind"] for x in h.hotel.fresh().logs_for(mine)["requests"]] == ["wake_up"]


def test_guest_routes_do_not_tell_which_rooms_are_taken(app, client, staff):
    room = desk_guest(staff, rich=False)
    free = hemy(app).ops.free_rooms()[0]
    answers = []
    for r_ in (room, free, "999"):
        r = client.post("/api/assistant/request", json={"room": r_, "kind": "wake_up", "detail": "06:30", "lang": "en"})
        answers.append((r.status_code, r.json()))
        bad = client.post("/api/assistant/request", json={"room": r_, "kind": "pizza", "lang": "en"})
        assert bad.status_code == 400 and bad.json()["error"] == "unknown_kind" and r_ not in bad.text
        assert client.post("/api/assistant/request", json={"room": r_, "kind": "wake_up", "detail": "soon"}).status_code == 400
        a = client.post("/api/assistant/ask", json={"text": "Wifi?", "lang": "en", "room": r_, "context": "checkin"}).json()
        assert a["logged"] is False
    assert answers[0] == answers[1] == answers[2] and answers[0][0] == 200
    assert [x["room"] for x in hemy(app).hotel.logs["requests"] if x.get("verified") is False] == [room]   # nothing for empty rooms


def test_request_details_keep_no_free_text(app, client, staff):
    room = desk_guest(staff, rich=False)
    h = hemy(app)
    n0 = len(h.hotel.fresh().logs["requests"])     # rows this test writes (the room may hold an earlier stay's rows)
    staff.post("/api/desk/event", json={"type": "request", "room": room, "kind": "taxi", "detail": "07:15 to the oncology clinic MARKER"})
    staff.post("/api/desk/event", json={"type": "request", "room": room, "kind": "taxi", "detail": "to the airport at 6.40 please MARKER"})
    staff.post("/api/desk/event", json={"type": "request", "room": room, "kind": "extra_towels", "detail": "my wife is ill MARKER"})
    r = client.post("/api/assistant/request", json={"room": room, "kind": "iron", "detail": "MARKER hurry", "lang": "en"})
    assert "MARKER" not in r.text
    details = [x["detail"] for x in h.hotel.logs["requests"][n0:] if x["room"] == room]
    assert details == ["07:15", "06:40 airport", "", ""]
    assert "MARKER" not in (h.hotel.folder / "requests.jsonl").read_text(encoding="utf-8")


# ====================================================================== 3. guest text and ids out of the logs
def test_access_log_has_no_query_and_no_session_id():
    from hemy.api import _QuietAccessLog
    f = _QuietAccessLog()

    def line(path):
        rec = logging.LogRecord("uvicorn.access", logging.INFO, "", 0, '%s - "%s %s HTTP/%s" %d',
                                ("127.0.0.1:5", "GET", path, "1.1", 200), None)
        assert f.filter(rec) is True
        return rec.getMessage()
    assert "SECRETTOKEN" not in line("/staff?key=SECRETTOKEN") and '"GET /staff HTTP/1.1"' in line("/staff?key=SECRETTOKEN")
    assert "Qm3xY9abCDEF" not in line("/api/lostkey/Qm3xY9abCDEF/answer")
    assert "/api/lostkey/…/answer" in line("/api/lostkey/Qm3xY9abCDEF/answer")
    assert "Zk81aaBBccDD" not in line("/api/checkin/Zk81aaBBccDD/confirm")
    assert '"GET /api/lostkey/start HTTP/1.1"' in line("/api/lostkey/start")
    assert '"GET /api/health HTTP/1.1"' in line("/api/health")


def test_rejected_model_replies_are_not_logged(tmp_path, caplog):
    """A reply that fails the porter's checks can echo the guest's words or the room: only the reason is logged."""
    porter_mod = pytest.importorskip("hemy.porter")
    from hemy.llm import LLMResult
    p = porter_mod.Porter(mode="live", base_url="http://127.0.0.1:9/v1", data_dir=tmp_path / "hotel")
    marker = "MARKERREPLY my wife is ill, room 214"

    async def fake(*a, **k):
        return LLMResult(True, text=marker, data={"answer": marker, "topic": "other", "actions": []}, ms=5)
    p.llm.text = fake
    p.llm.json = fake
    p.llm.chat = fake
    caplog.set_level(logging.DEBUG)
    tpl = {"id": "bar_item", "family": "bar", "text": {"en": "What did you order at our bar?"}}

    async def run():
        q = await p.phrase_question(tpl, "en", {"family": "bar"})
        s = await p.say("granted_full", "en", {"room": "214", "until": "Sunday, 11:00"})
        a = await p.answer_info("MARKERQUESTION is my wife's room 214 open?", "en", None)
        return q, s, a
    q, s, a = asyncio.run(run())
    assert "MARKER" not in q and "MARKER" not in s                               # the fallbacks were used
    logged = "\n".join(r.getMessage() for r in caplog.records)
    assert "rejected" in logged                                                  # the rejections were logged ...
    assert "MARKER" not in logged and "214" not in logged and "wife" not in logged   # ... without any text


def test_guest_words_reach_no_file(app, client, staff, tmp_path):
    room = desk_guest(staff)
    sid = client.post("/api/lostkey/start", json={"room": room, "lang": "en"}).json()["sid"]
    q = client.get(f"/api/lostkey/{sid}/question").json()
    client.post(f"/api/lostkey/{sid}/say", json={"text": "MARKERSAY I did not go to the bar"})
    client.post(f"/api/lostkey/{sid}/answer", json={"qid": q["qid"], "free_text": "MARKERFREE two beers I think"})
    client.post("/api/assistant/ask", json={"text": "MARKERASK when is breakfast?", "lang": "en", "room": room, "context": "checkin"})
    client.post("/api/lostkey/handover", json={"sid": sid, "lang": "en"})
    hemy(app).db.db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    hits = [str(f) for f in tmp_path.rglob("*") if f.is_file() and b"MARKER" in f.read_bytes()]
    assert hits == []
    assert "MARKER" not in json.dumps(staff.get("/api/events/recent?limit=200").json())


# ====================================================================== 4. what the pages promise
def test_apertus_gets_no_fact_of_the_stay_when_it_chooses(tmp_path):
    seen = []

    class Recorder(ReplayPorter):
        async def choose_question(self, context, eligible):
            seen.append((dict(context), [dict(e) for e in eligible]))
            return await super().choose_question(context, eligible)
    app = make_app(tmp_path, porter=Recorder())
    with TestClient(app) as c:
        room = desk_guest(c, adults=2, children=1, nights=3)
        run_session(c, app, room)
    assert seen
    for context, eligible in seen:
        assert set(context) == {"lang", "families_available", "remarks", "asked"}   # no party size, no nights
        for e in eligible:
            assert set(e) == {"id", "family", "info_bits", "summary"}


def test_the_hotel_question_reaches_the_model_without_the_room(tmp_path):
    seen = []

    class Recorder(ReplayPorter):
        async def answer_info(self, question, lang, room):
            seen.append(room)
            return await super().answer_info(question, lang, room)
    app = make_app(tmp_path, porter=Recorder())
    with TestClient(app) as c:
        room = desk_guest(c)
        r = c.post("/api/assistant/ask", json={"text": "When is breakfast?", "lang": "en", "room": room, "context": "lobby"})
        assert r.status_code == 200 and r.json()["answer"]
    assert seen == [None]                    # answering needs no room number, so the model never gets it


def test_a_wrong_parameter_is_not_repeated_in_the_error(client):
    r = client.get("/api/events/recent?limit=MARKERLIMIT")
    assert r.status_code == 422 and r.json()["error"] == "invalid_request" and "MARKER" not in r.text


def test_response_time_is_clamped_and_never_changes_the_weight(app, client, staff):
    room = desk_guest(staff)
    sid = client.post("/api/lostkey/start", json={"room": room, "lang": "en"}).json()["sid"]
    q = client.get(f"/api/lostkey/{sid}/question").json()
    sent = [10**9, -5, 2.5, True, "fast", None]
    weights = []
    for v in sent:
        if q.get("done"):
            break
        cur = hemy(app).db.session_get(sid)["state"]["current"]
        weights.append(cur["w_right"])
        q = client.post(f"/api/lostkey/{sid}/answer", json={"qid": q["qid"], "option_id": cur["true_ids"][0], "response_ms": v}).json()["next"]
    trace = hemy(app).db.session_get(sid)["trace"]
    assert [x["delta_bits"] for x in trace] == [round(w, 3) for w in weights]      # the weight fixed before the answer
    stored = [x["response_ms"] for x in trace]
    assert stored == [600000, 0, 2, None, None, None][:len(stored)]


def test_walkin_keeps_no_surname_and_no_form_field(app, client):
    w = client.post("/api/checkin/walkin", json={"first": "Noa", "lang": "en", "nights": 1, "adults": 1, "children": 0,
                                                 "breakfast": True, "participant": None}).json()
    cid = client.post("/api/checkin/start", json={"booking_ref": w["booking_ref"], "lang": "en"}).json()["cid"]
    client.post(f"/api/checkin/{cid}/document", json={"kind": "id_card"})
    reg = {"surname": "REALSURNAME", "given_names": "NOA", "nationality": "CHE", "birth_date": "1990-01-01",
           "address_city": "Basel", "address_country": "CH", "travel_purpose": "business"}
    r = client.post(f"/api/checkin/{cid}/confirm", json={"registration": reg, "notice_ack": True})
    assert r.status_code == 200
    h = hemy(app)
    stay = h.hotel.stay_by_ref(w["booking_ref"])
    assert stay["status"] == "in_house" and stay["guests"] == [{"first": "Noa", "last": ""}]
    assert "travel_purpose" not in stay
    text = (h.hotel.folder / "pms.json").read_text(encoding="utf-8")
    assert "REALSURNAME" not in text and "1990-01-01" not in text


def test_booking_search_needs_the_whole_name(app, client):
    h = hemy(app)
    b = next(s for s in h.hotel.stays if s["status"] == "booked" and len(s["guests"][0]["last"]) >= 5)
    last = b["guests"][0]["last"]
    assert client.post("/api/checkin/find", json={"query": last[:3]}).json()["matches"] == []
    assert client.post("/api/checkin/find", json={"query": last[:-1]}).json()["matches"] == []
    assert any(m["booking_ref"] == b["booking_ref"] for m in client.post("/api/checkin/find", json={"query": last.lower()}).json()["matches"])
    assert client.post("/api/checkin/find", json={"query": b["booking_ref"]}).json()["matches"][0]["booking_ref"] == b["booking_ref"]


def test_schedule_questions_come_only_after_a_right_answer(tmp_path, monkeypatch):
    """Whoever types an occupied room number must not be shown when the wake-up call or the taxi is.
    The evening's rule (after one right answer), kept as HEMY_SCHEDULE_AT_BITS=right with the evening's ranking
    and exclusions; the night pass's default (from 6 bits on) is tested in test_scoring.py."""
    monkeypatch.setenv("HEMY_SCHEDULE_AT_BITS", "right")
    monkeypatch.setenv("HEMY_EXCLUDES", "session")
    monkeypatch.setenv("HEMY_RANK", "own")
    app = make_app(tmp_path)
    with TestClient(app) as c:
        h = hemy(app)
        rng = random.Random(3)
        stranger, guest_first, guest_later = [], [], []
        for i in range(10):
            room = desk_guest(c, first=f"G{i}", participant=f"P{i:02d}", rich=False)
            for ev in ({"type": "request", "room": room, "kind": "wake_up", "detail": "06:45"},
                       {"type": "request", "room": room, "kind": "taxi", "detail": "08:00 airport"},
                       {"type": "request", "room": room, "kind": "late_checkout", "detail": "13:00"}):
                assert c.post("/api/desk/event", json=ev).status_code == 200
            for attempt in range(2 if i % 2 else 1):       # odd rooms: a stranger, both tries of the night
                sid = c.post("/api/lostkey/start", json={"room": room, "lang": "en"}).json()["sid"]
                q = c.get(f"/api/lostkey/{sid}/question").json()
                n = 0
                while not q.get("done"):
                    cur = h.db.session_get(sid)["state"]["current"]
                    if i % 2:      # "I don't know" and wrong taps only
                        stranger.append(cur["tid"])
                        wrong = [o["id"] for o in cur["options"] if o["id"] not in cur["true_ids"]]
                        oid = "dk" if rng.random() < 0.6 or not wrong else rng.choice(wrong)
                    else:          # even rooms: the guest, right answers
                        (guest_later if n else guest_first).append(cur["tid"])
                        oid = cur["true_ids"][0]
                    n += 1
                    q = c.post(f"/api/lostkey/{sid}/answer", json={"qid": q["qid"], "option_id": oid}).json()["next"]
            c.post("/api/staff/reset", json={})
        assert len(stranger) >= 20 and not (set(stranger) & SCHEDULE_TEMPLATES), sorted(set(stranger) & SCHEDULE_TEMPLATES)
        assert len(guest_first) == 5 and not (set(guest_first) & SCHEDULE_TEMPLATES)
        assert set(guest_later) & SCHEDULE_TEMPLATES            # asked once the guest has proved something


def test_closed_and_abandoned_sessions_keep_no_true_option(tmp_path):
    clock = config.HotelClock(30)
    app = make_app(tmp_path, clock=clock)
    with TestClient(app) as c:
        h = hemy(app)
        room = desk_guest(c)
        sid = c.post("/api/lostkey/start", json={"room": room, "lang": "en"}).json()["sid"]
        c.get(f"/api/lostkey/{sid}/question")
        ghost = c.post("/api/lostkey/start", json={"room": "999", "lang": "en"}).json()["sid"]     # unknown room
        c.get(f"/api/lostkey/{ghost}/question")
        assert h.db.session_get(sid)["state"]["current"]["true_ids"]
        assert h.db.session_get(ghost)["state"]["donor_id"]
        clock.offset_min += 2 * 24 * 60                    # two nights later somebody else starts a session
        other = desk_guest(c, first="Bo", participant="P02")
        c.post("/api/lostkey/start", json={"room": other, "lang": "en"})
        for s in (sid, ghost):
            row = h.db.session_get(s)
            assert row["status"] == "cancelled" and row["state"]["current"] is None and row["state"]["donor_id"] is None


# ====================================================================== 5. robustness
def test_wrong_types_give_a_4xx_not_a_500(client, staff):
    r = client.post("/api/lostkey/start", json={"room": "101", "lang": ["de"]})
    assert r.status_code == 200
    assert client.post("/api/lostkey/start", json={"room": ["101"], "lang": "en"}).status_code == 400
    assert client.post("/api/lostkey/start", json={"room": "٣٠١", "lang": "en"}).status_code == 400   # ASCII digits only
    assert client.post("/api/assistant/ask", json={"text": "Wifi?", "lang": {"a": 1}}).status_code == 200
    for body in ({"at": "ab:cd"}, {"at": "99:99"}, {"offset_minutes": [1]}):
        r = staff.post("/api/staff/clock", content=json.dumps(body), headers={"content-type": "application/json"})
        assert r.status_code == 400 and r.json()["error"] == "invalid_offset", body
    # night pass (S7): NaN, Infinity and numbers beyond a float are not JSON for this server: 400 at once
    for raw in ('{"offset_minutes": 1e400}', '{"offset_minutes": Infinity}', '{"offset_minutes": NaN}'):
        r = staff.post("/api/staff/clock", content=raw, headers={"content-type": "application/json"})
        assert r.status_code == 400 and r.json()["error"] == "invalid_json", raw
    assert config.parse_ts(1733340000) is None and config.parse_ts("nonsense") is None


def test_more_rooms_and_a_walkin_limit(app, client, staff):
    h = hemy(app)
    assert len(config.all_rooms()) == 90 and len(h.ops.free_rooms()) >= 45
    # night pass (S7): only walk-ins that were checked in count; bare walk-ins never close the kiosk
    for i in range(config.WALKINS_PER_NIGHT + 5):
        assert client.post("/api/checkin/walkin", json={"first": f"W{i}"}).status_code == 200
    for i in range(config.WALKINS_PER_NIGHT):
        w = client.post("/api/checkin/walkin", json={"first": f"V{i}"}).json()
        cid = client.post("/api/checkin/start", json={"booking_ref": w["booking_ref"]}).json()["cid"]
        r = client.post(f"/api/checkin/{cid}/confirm", json={"registration": {"surname": "X", "given_names": "Y"},
                                                             "notice_ack": True})
        assert r.status_code == 200, r.text
    r = client.post("/api/checkin/walkin", json={"first": "One more"})
    assert r.status_code == 409 and r.json()["error"] == "walkin_limit"
    assert staff.post("/api/desk/checkin", json={"first": "Desk", "participant": "P50"}).status_code == 200   # the desk still can


def test_handover_alert_reaches_staff_only(app, client, staff):
    # the engine decides HUMAN: staff are told, with the room; a client without the token is told nothing
    sid = client.post("/api/lostkey/start", json={"room": "999", "lang": "de"}).json()["sid"]
    q = client.get(f"/api/lostkey/{sid}/question").json()
    while not q.get("done"):
        q = client.post(f"/api/lostkey/{sid}/answer", json={"qid": q["qid"], "option_id": "dk"}).json()["next"]
    assert q["outcome"] == "HUMAN"
    ev = [e["data"] for e in staff.get("/api/events/recent?limit=200").json()["events"] if e["event"] == "handover"]
    assert len(ev) == 1 and ev[0]["room"] == "999" and ev[0]["lang"] == "de" and ev[0]["reason"] == "decision"
    # the kiosk's own hand-over (the guest asked for a person): no room needed; repeated calls give one alert
    # (night call on: the first answer also carries the call; the ones the limit refuses carry nothing)
    answers = [client.post("/api/lostkey/handover", json={"lang": "fr"}).json() for _ in range(5)]
    assert answers[0]["ok"] is True and answers[0]["help"]["state"] == "calling"
    assert answers[1:] == [{"ok": True}] * 4
    ev = [e["data"] for e in staff.get("/api/events/recent?limit=200").json()["events"] if e["event"] == "handover"]
    assert len(ev) == 2 and ev[1]["reason"] == "guest_asked" and ev[1]["lang"] == "fr" and ev[1]["room"] is None
    assert client.get("/api/events/recent?limit=200").json()["events"] == []


def test_startup_fails_on_a_broken_hotel_file(tmp_path):
    app = make_app(tmp_path)
    (tmp_path / "hotel" / "pms.json").write_text("{ this is not json", encoding="utf-8")
    with pytest.raises(Exception):
        with TestClient(app):
            pass
