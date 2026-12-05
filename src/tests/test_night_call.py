"""The night call (docs/night/NIGHT-CALL.md; what was built and measured: docs/night/NIGHT-CALL-BUILD.md).

A session that ends HUMAN, or a hand-over the robot screen asks for, alerts the manager on /staff; the night
manager releases a key until 07:00 there, or comes in person. The robot screen's answers never depend on why Hemy
handed over. HEMY_NIGHT_CALL=off gives the answers of the evening.
"""
from __future__ import annotations

import dataclasses
import json
import logging

import pytest
from fastapi.testclient import TestClient

from hemy import config, nightcall
from hemy.api import create_app
from hemy.config import NIGHT_NUMBER, HotelClock, Settings, hotel_night
from hemy.engine import ReplayPorter
from hemy.events import public_view
from hemy.i18n import t
from test_engine import desk_guest, hemy, make_app, run_session, without_call_id

TOKEN = "test-staff-token-1234"
STAFF = {"X-Hemy-Staff": TOKEN}
EVENING_HUMAN_FIELDS = {"done", "outcome", "title", "message", "key", "night_number"}


@pytest.fixture
def clock():
    return HotelClock(30)


@pytest.fixture
def app(tmp_path, clock):
    return make_app(tmp_path, clock=clock)


@pytest.fixture
def client(app):
    with TestClient(app) as c:
        yield c


def staff_events(app, name):
    return [e["data"] for e in hemy(app).events.recent if e["event"] == name]


def night_of(app):
    return hotel_night(hemy(app).clock.now()).isoformat()


def human(client, app, room, lang="en"):
    """A session that ends with the manager ("I don't know" throughout). Returns (sid, result)."""
    sid, res, _ = run_session(client, app, room, lang=lang, strategy="dk")
    assert res["outcome"] == "HUMAN", res
    return sid, res


def calls(client, **kw):
    r = client.get("/api/staff/calls", **kw)
    assert r.status_code == 200, r.text
    return r.json()["calls"]


def act(client, cid, action, confirm=None, **kw):
    body = {"action": action}
    if confirm is not None:
        body["confirm"] = confirm
    return client.post(f"/api/staff/call/{cid}", json=body, **kw)


def audit(app, kind):
    return [r for r in hemy(app).db.audit_recent(500) if r["kind"] == kind]


# ====================================================================== settings
def test_settings(monkeypatch, tmp_path):
    monkeypatch.setenv("HEMY_STATE", str(tmp_path / "st"))
    for k in config.PASS_SETTINGS:
        monkeypatch.delenv(k, raising=False)
    d = Settings.from_env()
    assert d.night_call is True and d.night_call_wait_s == 60
    assert d.pass_values()["HEMY_NIGHT_CALL"] == "on" and d.pass_values()["HEMY_NIGHT_CALL_WAIT_S"] == "60"
    assert config.PASS_SETTINGS["HEMY_NIGHT_CALL"].old == "off"
    monkeypatch.setenv("HEMY_NIGHT_CALL", "OFF")
    monkeypatch.setenv("HEMY_NIGHT_CALL_WAIT_S", "5")                 # clamped to 10 .. 600
    o = Settings.from_env()
    assert o.night_call is False and o.night_call_wait_s == 10
    monkeypatch.setenv("HEMY_NIGHT_CALL", "maybe")                     # a typo keeps the default
    monkeypatch.setenv("HEMY_NIGHT_CALL_WAIT_S", "90")
    o = Settings.from_env()
    assert o.night_call is True and o.night_call_wait_s == 90


# ====================================================================== what the robot screen gets
def test_human_result_carries_help_and_the_alert_text(client, app):
    room = desk_guest(client, lang="de")
    sid, res = human(client, app, room, lang="de")
    assert set(res) == EVENING_HUMAN_FIELDS | {"help"}                 # every field of the evening, plus help
    assert res["message"] == t("handover_call", "de") and NIGHT_NUMBER not in res["message"]
    assert res["night_number"] == NIGHT_NUMBER and res["key"] is None
    assert set(res["help"]) == {"call", "state", "wait_s"} and res["help"]["state"] == "calling"
    assert res["help"]["wait_s"] == 60
    cid = res["help"]["call"]
    assert len(cid) == 22                                               # 128 random bits, URL-safe
    r = client.get(f"/api/lostkey/call/{cid}")
    assert r.status_code == 200 and r.json() == {"state": "calling", "key": None, "wait_s": 60}
    # the staff event of the evening, with the call; the new staff-only event "call"
    ho = [d for d in staff_events(app, "handover") if d["sid"] == sid]
    assert ho and ho[0]["call"] == cid and ho[0]["reason"] == "decision" and ho[0]["why"] == "decision"
    assert [d["state"] for d in staff_events(app, "call") if d["id"] == cid] == ["calling"]
    assert public_view("call", {"id": cid, "state": "calling"}) is None   # never to a client without the token


@pytest.mark.parametrize("lang", ["en", "de", "fr", "it"])
def test_alert_text(lang):
    txt = t("handover_call", lang)
    assert "{" not in txt and NIGHT_NUMBER not in txt and "ß" not in txt
    low = txt.lower()
    # Hemy has alerted the manager: no voice or video link is claimed, no number to call
    for word in ("call you", "calls", "video", "see you", "sees", "anruf", "ruft", "rufen sie", "appel", "appelle",
                 "chiam", "telefon", "phone", "téléphone"):
        assert word not in low, (lang, word)
    assert {"en": "alerted", "de": "benachrichtigt", "fr": "prévenu", "it": "avvisato"}[lang] in low
    assert {"en": "please stay", "de": "bitte bleiben sie", "fr": "restez ici", "it": "rimanga qui"}[lang] in low
    for word in ("right", "correct", "richtig", "stimmt", "korrekt", "juste", "giusto", "esatto"):
        assert word not in low.split(), (lang, word)


def test_robot_answers_are_the_same_whatever_the_reason(client, app):
    """A refusal, an unknown room, a room that already has a key tonight, a room at its limit and a hotel pause:
    the robot screen gets the same fields, values and size (apart from the random id), and its call answers alike."""
    h = hemy(app)
    out = {}
    # 1. refusal by the score, 2. unknown room
    ra = desk_guest(client, first="Ada", participant="P11")
    _, out["decision"] = human(client, app, ra)
    _, out["unknown_room"] = human(client, app, "998")
    client.post("/api/staff/reset", json={})                           # (no hotel pause yet)
    # 3. second key: a genuine guest got a key, a second genuine try goes to a person
    rb = desk_guest(client, first="Bea", participant="P12")
    assert run_session(client, app, rb)[1]["outcome"] == "FULL"
    h.db.clear_used(h.hotel.in_house_by_room(rb)["stay_id"])
    _, out["second_key"], _ = run_session(client, app, rb)
    # 4. room limit: the third try of the night on a room is refused at the start
    rc = desk_guest(client, first="Cleo", participant="P13")
    assert run_session(client, app, rc)[1]["outcome"] == "FULL"
    h.db.clear_used(h.hotel.in_house_by_room(rc)["stay_id"])
    run_session(client, app, rc)
    _, out["room_limit"], n = run_session(client, app, rc)
    assert n == 0
    # 5. hotel pause: three failed sessions without any right answer tonight, the next start goes to a person
    rd = desk_guest(client, first="Dina", participant="P14")
    for r in (rd, "997", "996"):
        human(client, app, r)
    assert h.engine.hotel_state(night_of(app), h.clock.now())["blocked"]
    _, out["hotel_wait"], n = run_session(client, app, desk_guest(client, first="Ella", participant="P15"))
    assert n == 0
    reasons = {c["id"]: c["reason"] for c in calls(client)}
    assert [reasons[r["help"]["call"]] for r in out.values()] == list(out)   # each case is what its name says
    masked = {k: without_call_id(v) for k, v in out.items()}
    first = masked["decision"]
    for k, v in masked.items():
        assert set(v) == set(first), k
        for f in first:                                                 # field by field
            assert v[f] == first[f], (k, f)
        assert json.dumps(out[k], sort_keys=True).__len__() == json.dumps(out["decision"], sort_keys=True).__len__()
    polls = [client.get(f"/api/lostkey/call/{r['help']['call']}").json() for r in out.values()]
    assert all(p == polls[0] for p in polls) and polls[0] == {"state": "calling", "key": None, "wait_s": 60}


def test_handover_route_answers_with_a_call_and_keeps_its_limit(client, app):
    a = client.post("/api/lostkey/handover", json={"lang": "it"}).json()
    b = client.post("/api/lostkey/handover", json={"lang": "it"}).json()
    assert a["ok"] is True and set(a["help"]) == {"call", "state", "wait_s"} and a["help"]["state"] == "calling"
    assert b == {"ok": True}                                            # refused by the limit: no call
    cs = calls(client)
    assert [c["id"] for c in cs] == [a["help"]["call"]] and cs[0]["reason"] == "guest_asked"
    assert cs[0]["room"] is None and cs[0]["known"] is False and cs[0]["can_key"] is False
    ho = staff_events(app, "handover")
    assert ho[-1]["call"] == a["help"]["call"] and ho[-1]["reason"] == "guest_asked"
    hemy(app).engine._handover_at = 0.0                                 # 20 s later
    room = desk_guest(client)
    sid = client.post("/api/lostkey/start", json={"room": room, "lang": "en"}).json()["sid"]
    c = client.post("/api/lostkey/handover", json={"sid": sid, "lang": "en", "reason": "error"}).json()
    v = [x for x in calls(client) if x["id"] == c["help"]["call"]][0]
    assert v["reason"] == "error" and v["room"] == room and v["known"] is True and v["sid"] == sid


def test_unknown_call_is_404(client, app):
    for cid in ("A" * 22, "not-a-call", "x", "../../etc", "A" * 200):
        r = client.get(f"/api/lostkey/call/{cid}")
        assert r.status_code == 404 and r.json()["error"] in ("unknown_call", "not_found")
        assert act(client, cid, "seen").status_code == 404
    _, res = human(client, app, "998")
    assert act(client, res["help"]["call"], "dance").status_code == 400


def test_staff_routes_need_the_token(tmp_path):
    app = make_app(tmp_path, staff_token=TOKEN)
    with TestClient(app) as c:
        a = c.post("/api/lostkey/handover", json={"lang": "en"}).json()
        cid = a["help"]["call"]
        assert c.get("/api/staff/calls").status_code == 401
        assert c.post(f"/api/staff/call/{cid}", json={"action": "seen"}).status_code == 401
        assert c.post(f"/api/staff/call/{cid}", json={"action": "key", "confirm": True}).status_code == 401
        assert c.get(f"/api/lostkey/call/{cid}").status_code == 200       # the robot screen: the id is the secret
        assert c.get("/api/staff/calls", headers=STAFF).json()["calls"][0]["state"] == "calling"
        assert c.post(f"/api/staff/call/{cid}", json={"action": "seen"}, headers=STAFF).json()["state"] == "seen"
        # a client without the token sees no call and no hand-over in the event stream
        names = {e["event"] for e in c.get("/api/events/recent?limit=200").json()["events"]}
        assert not names & {"call", "handover"}
        assert {"call", "handover"} <= {e["event"] for e in
                                        c.get("/api/events/recent?limit=200", headers=STAFF).json()["events"]}


# ====================================================================== the manager releases a key
def test_released_key_takes_the_path_of_a_night_key(client, app, clock):
    h = hemy(app)
    room = desk_guest(client, first="Lena", participant="P01", lang="de")
    stay = h.hotel.in_house_by_room(room)
    sid, res = human(client, app, room, lang="de")
    cid = res["help"]["call"]
    night = night_of(app)
    counter_before = dict(h.db.counter(room, night))
    hotel_before = h.engine.hotel_state(night, h.clock.now())
    v = calls(client)[0]
    assert (v["id"], v["state"], v["reason"], v["room"], v["known"], v["name"], v["participant"]) == \
        (cid, "calling", "decision", room, True, "Lena", "P01")
    assert v["outcome"] == "HUMAN" and v["trace"] and v["tries_tonight"] == 1 and v["key_tonight"] is None
    assert v["guest_present"] is False and v["can_key"] is False      # the robot screen has not asked yet
    r = act(client, cid, "key")
    assert r.status_code == 409 and r.json()["error"] == "guest_left"
    assert client.get(f"/api/lostkey/call/{cid}").json()["state"] == "calling"
    v = calls(client)[0]
    assert v["guest_present"] is True and v["can_key"] is True
    assert act(client, cid, "seen").json()["state"] == "seen"
    assert client.get(f"/api/lostkey/call/{cid}").json() == {"state": "seen", "key": None, "wait_s": 60}
    r = act(client, cid, "key")
    assert r.status_code == 200, r.text
    v = r.json()
    assert v["state"] == "key" and v["open"] is False and v["key_tonight"]["by"] == "night_manager"
    # the robot screen gets the key
    p = client.get(f"/api/lostkey/call/{cid}").json()
    until = h.db.key_get(room)["valid_until"]
    assert p == {"state": "key", "key": {"room": room, "valid_until": until}, "wait_s": 60}
    assert until[11:16] == "07:00"
    # the door mock opens until 07:00 (the public end of a night key)
    d = client.get(f"/api/door/{room}").json()
    assert d["state"] == "open" and d["valid_until"] == until and d["until_checkout"] is False
    # the key record, the outbox entry with the manager's line, the flag, the audit line
    k = h.db.key_get(room)
    assert k["outcome"] == "LIMITED" and k["sid"] == "call:" + cid
    ob = [o for o in h.db.outbox() if o["room"] == room and o["kind"] == "was_this_you"]
    assert len(ob) == 1 and ob[0]["stay_id"] == stay["stay_id"]
    assert ob[0]["text"] == t("was_this_you", "de", room=room, time=k["issued_at"][11:16]) + " " + \
        t("was_this_you_released", "de")
    assert "ß" not in ob[0]["text"]
    fl = [f for f in h.db.flags() if f["room"] == room]
    assert [f["kind"] for f in fl] == ["confirm_id_at_breakfast"] and fl[0]["stay_id"] == stay["stay_id"]
    rel = audit(app, "staff_release")
    assert len(rel) == 1 and rel[0]["sid"] == sid and rel[0]["data"]["call"] == cid and rel[0]["data"]["until"] == until
    # events: the reduced key_issued for everyone, the call's states for staff
    ki = staff_events(app, "key_issued")[-1]
    assert ki["room"] == room and ki["by"] == "staff" and ki["outcome"] == "LIMITED"
    assert public_view("key_issued", ki) == {"room": room, "valid_until": until, "until_checkout": False}
    assert [d["state"] for d in staff_events(app, "call") if d["id"] == cid] == ["calling", "seen", "key"]
    # the session's outcome stays HUMAN; no counter or limit changed
    row = h.db.session_get(sid)
    assert row["outcome"] == "HUMAN"
    assert dict(h.db.counter(room, night)) == counter_before
    hs = h.engine.hotel_state(night, h.clock.now())
    assert (hs["failed"], hs["blocked"]) == (hotel_before["failed"], hotel_before["blocked"])
    # the staff report: "released" on the session, the number for the morning report (a number only)
    rep = client.get("/api/staff/report").json()
    s = [x for x in rep["sessions"] if x["sid"] == sid][0]
    assert s["outcome"] == "HUMAN" and s["released"] == {"by": "staff", "at": v["decided_at"], "until": until}
    assert all(x["released"] is None for x in rep["sessions"] if x["sid"] != sid)
    assert rep["night_manager_keys"] == 1
    assert "1 key(s) until 07:00 released by the manager tonight." in rep["report_text"]
    # once released, never again; and nothing else can be decided
    for action in ("key", "coming", "seen"):
        r = act(client, cid, action, confirm=True)
        assert r.status_code == 409 and r.json()["error"] == "already_decided", action
    assert len(audit(app, "staff_release")) == 1 and len([o for o in h.db.outbox() if o["room"] == room]) == 1
    # the second-key rule sees the manager's key: a later try of the room goes to a person
    h.db.clear_used(stay["stay_id"])
    _, again, _ = run_session(client, app, room)
    assert again["outcome"] == "HUMAN"
    assert "second_key" in h.db.session_get(staff_events(app, "handover")[-1]["sid"])["caps"]


def test_report_input_gets_the_number_only(client, app):
    """The porter gets the sessions as before plus the number of keys the manager released (no room)."""
    seen = {}

    class Porter(ReplayPorter):
        async def morning_report(self, sessions, lang="en"):
            seen["n"] = getattr(sessions, "night_manager_keys", None)
            seen["rows"] = list(sessions)
            return "Night report: written by the porter."

    h = hemy(app)
    h.engine.porter = Porter()
    room = desk_guest(client)
    _, res = human(client, app, room)
    cid = res["help"]["call"]
    client.get(f"/api/lostkey/call/{cid}")
    assert act(client, cid, "key").status_code == 200
    client.get("/api/staff/report")                                     # the porter writes in the background
    import time as _t
    for _ in range(100):
        if h._report[0] and "porter" in (h._report[1] or ""):
            break
        _t.sleep(0.02)
        client.get("/api/staff/report")
    assert seen["n"] == 1 and all(set(r) == {"room", "outcome", "n_questions", "labels", "caps", "label", "notice"}
                                  for r in seen["rows"])
    assert not any(r["notice"] for r in seen["rows"])                 # the HUMAN session sent no notice of Hemy
    rep = client.get("/api/staff/report").json()
    assert rep["report_text"].splitlines() == ["Night report: written by the porter.",
                                               "1 key(s) until 07:00 released by the manager tonight."]


def test_key_refusals(client, app, clock):
    h = hemy(app)
    # no stay: a room nobody sleeps in
    _, ru = human(client, app, "998")
    cu = ru["help"]["call"]
    client.get(f"/api/lostkey/call/{cu}")
    r = act(client, cu, "key", confirm=True)
    assert r.status_code == 409 and r.json()["error"] == "no_stay"
    # the guest left: the robot screen stopped asking more than 10 s ago
    room = desk_guest(client, first="Ida", participant="P21")
    _, res = human(client, app, room)
    cid = res["help"]["call"]
    client.get(f"/api/lostkey/call/{cid}")
    clock.offset_min += 1
    v = [x for x in calls(client) if x["id"] == cid][0]
    assert v["guest_present"] is False and v["can_key"] is False
    r = act(client, cid, "key")
    assert r.status_code == 409 and r.json()["error"] == "guest_left"
    # already decided: "I'm coming" first
    client.get(f"/api/lostkey/call/{cid}")
    assert act(client, cid, "coming").json()["state"] == "coming"
    assert act(client, cid, "coming").json()["state"] == "coming"     # a second tap changes nothing
    r = act(client, cid, "key", confirm=True)
    assert r.status_code == 409 and r.json()["error"] == "already_decided"
    assert client.get(f"/api/lostkey/call/{cid}").json() == {"state": "coming", "key": None, "wait_s": 60}
    assert h.db.key_get(room) is None and audit(app, "staff_release") == []
    # a key was already issued tonight: only with confirm
    rk = desk_guest(client, first="Jo", participant="P22")
    assert run_session(client, app, rk)[1]["outcome"] == "FULL"
    first_key = dict(h.db.key_get(rk))
    h.db.clear_used(h.hotel.in_house_by_room(rk)["stay_id"])
    _, r2, _ = run_session(client, app, rk)
    assert r2["outcome"] == "HUMAN"
    c2 = r2["help"]["call"]
    client.get(f"/api/lostkey/call/{c2}")
    v = [x for x in calls(client) if x["id"] == c2][0]
    assert v["reason"] == "second_key" and v["key_tonight"]["outcome"] == "FULL" and v["key_tonight"]["by"] == "hemy"
    for confirm in (None, False, "yes", 1):
        r = act(client, c2, "key", confirm=confirm)
        assert r.status_code == 409 and r.json()["error"] == "key_exists", confirm
    assert dict(h.db.key_get(rk)) == first_key
    r = act(client, c2, "key", confirm=True)
    assert r.status_code == 200 and r.json()["state"] == "key"
    assert audit(app, "staff_release")[0]["data"]["confirm"] is True
    assert audit(app, "staff_release")[0]["data"]["key_before"]["outcome"] == "FULL"


def test_two_taps_release_one_key(client, app):
    room = desk_guest(client)
    _, res = human(client, app, room)
    cid = res["help"]["call"]
    client.get(f"/api/lostkey/call/{cid}")
    codes = [act(client, cid, "key").status_code for _ in range(3)]
    assert codes == [200, 409, 409]
    assert len(audit(app, "staff_release")) == 1
    assert len([o for o in hemy(app).db.outbox() if o["room"] == room]) == 1
    assert len([f for f in hemy(app).db.flags() if f["room"] == room]) == 1
    # the store refuses a second change of a decided call by itself too (the check and the change are one statement)
    assert hemy(app).db.call_move(cid, "key", nightcall.OPEN) is False


def test_calls_list_order_and_missed(client, app, clock):
    a = client.post("/api/lostkey/handover", json={"lang": "en"}).json()["help"]["call"]
    clock.offset_min += 11
    hemy(app).engine._handover_at = 0.0
    b = client.post("/api/lostkey/handover", json={"lang": "en"}).json()["help"]["call"]
    cs = calls(client)
    assert [c["id"] for c in cs] == [b, a]                              # open first: a is missed
    assert [c["state"] for c in cs] == ["calling", "missed"] and cs[1]["open"] is False and cs[1]["age_s"] >= 600
    hemy(app).engine._handover_at = 0.0
    c = client.post("/api/lostkey/handover", json={"lang": "en"}).json()["help"]["call"]
    act(client, b, "coming")
    cs = calls(client)
    assert [x["id"] for x in cs] == [c, b, a]                           # open, then decided and missed, newest first
    # the robot screen keeps the stored state: a missed call is still "calling" there
    assert client.get(f"/api/lostkey/call/{a}").json()["state"] == "calling"


def test_access_log_hides_call_ids():
    from hemy.api import _QuietAccessLog
    f = _QuietAccessLog()

    def line(path):
        rec = logging.LogRecord("uvicorn.access", logging.INFO, "", 0, '%s - "%s %s HTTP/%s" %d',
                                ("127.0.0.1:5", "GET", path, "1.1", 200), None)
        f.filter(rec)
        return rec.getMessage()
    assert "Qm3xY9abCDEFqwertyuiop" not in line("/api/lostkey/call/Qm3xY9abCDEFqwertyuiop")
    assert "/api/lostkey/call/…" in line("/api/lostkey/call/Qm3xY9abCDEFqwertyuiop")
    assert "/api/staff/call/…" in line("/api/staff/call/Qm3xY9abCDEFqwertyuiop")
    assert '"GET /api/staff/calls HTTP/1.1"' in line("/api/staff/calls")


# ====================================================================== HEMY_NIGHT_CALL=off: the evening
def off_app(tmp_path, staff_token=None, clock=None):
    make_app(tmp_path)                                                   # writes the hotel
    s = Settings(mode="replay", data_dir=tmp_path / "hotel", state_dir=tmp_path / "state", pad_ms={},
                 staff_token=staff_token, night_call=False)
    return create_app(s, porter=ReplayPorter(), clock=clock or HotelClock(30))


def test_off_gives_the_evening(tmp_path):
    app = off_app(tmp_path, staff_token=TOKEN)
    with TestClient(app) as c:
        h = hemy(app)
        assert h.engine.night_call is False
        hd = c.get("/api/health").json()
        assert hd["night_call"] is False
        r = c.post("/api/desk/checkin", headers=STAFF, json={"first": "Noa", "participant": "P31", "lang": "fr",
                                                              "adults": 1, "children": 0, "nights": 2})
        room = r.json()["room"]
        sid = c.post("/api/lostkey/start", json={"room": room, "lang": "fr"}).json()["sid"]
        q = c.get(f"/api/lostkey/{sid}/question").json()
        while not q.get("done"):
            q = c.post(f"/api/lostkey/{sid}/answer", json={"qid": q["qid"], "option_id": "dk"}).json()["next"]
        assert q == {"done": True, "outcome": "HUMAN", "title": t("title_human", "fr"),
                     "message": t("handover", "fr", night_number=NIGHT_NUMBER), "key": None,
                     "night_number": NIGHT_NUMBER}
        assert c.post("/api/lostkey/handover", json={"lang": "fr"}).json() == {"ok": True}
        # the new routes do not exist: the answer of a route that never existed, with or without the token
        nothing = c.get("/api/staff/nonexistent-route")
        assert nothing.status_code == 404
        for hdr in ({}, STAFF):
            for r in (c.get("/api/lostkey/call/" + "A" * 22, headers=hdr), c.get("/api/staff/calls", headers=hdr),
                      c.post("/api/staff/call/" + "A" * 22, json={"action": "seen"}, headers=hdr)):
                assert r.status_code == 404 and r.json() == nothing.json()
        evs = c.get("/api/events/recent?limit=200", headers=STAFF).json()["events"]
        assert not [e for e in evs if e["event"] == "call"]
        ho = [e["data"] for e in evs if e["event"] == "handover"]
        assert len(ho) == 2 and all("call" not in d for d in ho)
        rep = c.get("/api/staff/report", headers=STAFF).json()
        assert "night_manager_keys" not in rep and all("released" not in s for s in rep["sessions"])
        assert '"help"' not in json.dumps(rep)
        assert h.db.calls_for_night(night_of(app)) == []
        assert "manager" not in rep["report_text"]


def test_off_and_on_differ_only_by_the_call(tmp_path):
    """The same guest and the same taps, once with the night call off and once on: the robot screen's answers are
    the same apart from the HUMAN result's text and its "help" (and health's night_call)."""
    outs = {}
    for mode in ("off", "on"):
        d = tmp_path / mode
        app = off_app(d) if mode == "off" else make_app(d)
        with TestClient(app) as c:
            h = hemy(app)
            h.engine.rng.seed(5)
            room = desk_guest(c)
            st = c.post("/api/lostkey/start", json={"room": room, "lang": "en"}).json()
            shapes = {("start", tuple(sorted(st)), st["greeting"], st["max_questions"])}
            sid = st["sid"]
            q = c.get(f"/api/lostkey/{sid}/question").json()
            while not q.get("done"):
                shapes.add(("question", tuple(sorted(q))))
                q = c.post(f"/api/lostkey/{sid}/answer", json={"qid": q["qid"], "option_id": "dk"}).json()["next"]
            outs[mode] = (shapes, q)
    (s_off, r_off), (s_on, r_on) = outs["off"], outs["on"]
    assert s_off == s_on                                                # the start and every question alike
    assert set(r_on) - set(r_off) == {"help"}
    assert {k: v for k, v in r_on.items() if k not in ("help", "message")} == \
        {k: v for k, v in r_off.items() if k != "message"}
    assert r_off["message"] == t("handover", "en", night_number=NIGHT_NUMBER)
    assert r_on["message"] == t("handover_call", "en")


def test_settings_route_lists_the_night_call(tmp_path):
    app = make_app(tmp_path)
    with TestClient(app) as c:
        vals = {s["name"]: s for s in c.get("/api/staff/settings").json()["settings"]}
        assert vals["HEMY_NIGHT_CALL"]["value"] == "on" and vals["HEMY_NIGHT_CALL"]["changed"] is False
        assert vals["HEMY_NIGHT_CALL_WAIT_S"]["value"] == "60"
    app = off_app(tmp_path / "x")
    with TestClient(app) as c:
        vals = {s["name"]: s for s in c.get("/api/staff/settings").json()["settings"]}
        assert vals["HEMY_NIGHT_CALL"]["value"] == "off" and vals["HEMY_NIGHT_CALL"]["changed"] is True
