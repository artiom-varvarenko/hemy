"""Night fix pass, role "server" (docs/night/SERVER.md): one or more tests per item S1-S8.

Every new rule has a setting whose other value gives the behaviour before the pass; the old behaviour is pinned
here too (and in test_engine.py through old_rules()).
"""
from __future__ import annotations

import asyncio
import dataclasses
import json

import httpx
import pytest
from fastapi.testclient import TestClient

from hemy import api as api_mod
from hemy import config
from hemy.api import create_app
from hemy.config import GLOBAL_FAILED_LOCK, HotelClock, Settings, hotel_night
from hemy.engine import ReplayPorter
from hemy.events import EVENT_NAMES, night_key_end, public_view
from test_engine import desk_guest, hemy, make_app, run_session, true_option, without_call_id

TOKEN = "night-pass-token-5678"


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


def kiosk_checkin(client, app):
    """A whole kiosk check-in of a booked guest. Returns (cid, room)."""
    b = next(s for s in hemy(app).hotel.fresh().stays if s["status"] == "booked" and not s.get("walk_in"))
    cid = client.post("/api/checkin/start", json={"booking_ref": b["booking_ref"], "lang": "en"}).json()["cid"]
    doc = client.post(f"/api/checkin/{cid}/document", json={"kind": "passport"}).json()["fields"]
    r = client.post(f"/api/checkin/{cid}/confirm", json={"registration": {"surname": doc["surname"],
                                                                          "given_names": doc["given_names"]},
                                                         "notice_ack": True})
    assert r.status_code == 200, r.text
    return cid, r.json()["room"]


def staff_events(app, name):
    return [e["data"] for e in hemy(app).events.recent if e["event"] == name]


def play(client, app, room, strategy="genuine", lang="en", cancel_after=None):
    """genuine | dk | wrong | first_right (one right answer, then "I don't know"). Returns (sid, result, n)."""
    sid = client.post("/api/lostkey/start", json={"room": room, "lang": lang}).json()["sid"]
    q = client.get(f"/api/lostkey/{sid}/question").json()
    n = 0
    while not q.get("done"):
        if cancel_after is not None and n >= cancel_after:
            assert client.post(f"/api/lostkey/{sid}/cancel").status_code == 200
            return sid, None, n
        cur = hemy(app).db.session_get(sid)["state"]["current"]
        wrong = [o["id"] for o in cur["options"] if o["id"] not in cur["true_ids"]]
        if strategy == "genuine" or (strategy == "first_right" and n == 0):
            oid = cur["true_ids"][0]
        elif strategy == "wrong" and wrong:
            oid = wrong[0]
        else:
            oid = "dk"
        q = client.post(f"/api/lostkey/{sid}/answer", json={"qid": q["qid"], "option_id": oid}).json()["next"]
        n += 1
    return sid, q, n


def night_of(app):
    return hotel_night(hemy(app).clock.now()).isoformat()


# ====================================================================== S1: one cid, one topic and one request
def test_checkin_proves_one_topic_and_one_request(client, app):
    h = hemy(app)
    cid, room = kiosk_checkin(client, app)
    stay = h.hotel.in_house_by_room(room)
    asks = [client.post("/api/assistant/ask", json={"text": t, "lang": "en", "room": room, "context": "checkin",
                                                    "cid": cid}).json()["logged"]
            for t in ("When is breakfast?", "What is the wifi?", "Can I park here?")]
    assert asks == [True, False, False]
    conf = [client.post("/api/assistant/request", json={"room": room, "kind": k, "detail": d, "lang": "en",
                                                        "cid": cid}).json()["confirmation"]
            for k, d in (("wake_up", "06:30"), ("taxi", "05:40 airport"), ("late_checkout", "13:00"))]
    assert "reception will confirm" not in conf[0] and all("reception will confirm" in c for c in conf[1:])
    ev = h.hotel.fresh().logs_for(stay)            # what the lost-key questions are built from
    assert [x["kind"] for x in ev["requests"]] == ["wake_up"] and len(ev["hemy_checkin"]) == 1
    extra = [x for x in h.hotel.logs["requests"] if x["room"] == room and x.get("verified") is False]
    assert [x["kind"] for x in extra] == ["taxi", "late_checkout"]   # kept for the reception, never asked about


def test_checkin_proof_ends_after_five_minutes(client, app, clock):
    cid, room = kiosk_checkin(client, app)
    clock.offset_min += 6
    r = client.post("/api/assistant/request", json={"room": room, "kind": "wake_up", "detail": "06:30", "lang": "en",
                                                    "cid": cid}).json()
    assert "reception will confirm" in r["confirmation"]
    assert client.post("/api/assistant/ask", json={"text": "Breakfast?", "lang": "en", "room": room,
                                                   "context": "checkin", "cid": cid}).json()["logged"] is False


def test_checkin_proof_old_setting(client, app, clock):
    h = hemy(app)
    h.settings.checkin_proof_min, h.settings.checkin_proof_uses = 30, 0     # before the pass
    cid, room = kiosk_checkin(client, app)
    clock.offset_min += 20
    for d in ("06:30", "07:00", "07:30"):
        r = client.post("/api/assistant/request", json={"room": room, "kind": "wake_up", "detail": d, "lang": "en",
                                                        "cid": cid}).json()
        assert "reception will confirm" not in r["confirmation"]
    assert len(h.hotel.fresh().logs_for(h.hotel.in_house_by_room(room))["requests"]) == 3


def test_checkin_proof_zero_minutes_proves_nothing(client, app):
    hemy(app).settings.checkin_proof_min = 0
    cid, room = kiosk_checkin(client, app)
    r = client.post("/api/assistant/request", json={"room": room, "kind": "wake_up", "detail": "06:30", "lang": "en",
                                                    "cid": cid}).json()
    assert "reception will confirm" in r["confirmation"]


# ====================================================================== S2: no second key in a night
class SayLog(ReplayPorter):
    def __init__(self):
        self.kinds = []

    async def say(self, kind, lang, slots):
        self.kinds.append(kind)
        return await super().say(kind, lang, slots)


def test_second_key_goes_to_a_person(tmp_path):
    porter = SayLog()
    app = make_app(tmp_path, porter=porter)
    with TestClient(app) as c:
        h = hemy(app)
        room = desk_guest(c)
        stay = h.hotel.in_house_by_room(room)
        _, r1, _ = run_session(c, app, room)
        assert r1["outcome"] == "FULL"
        key_before = dict(h.db.key_get(room))
        h.db.clear_used(stay["stay_id"])             # the second try gets the same strong questions
        porter.kinds.clear()
        sid2, r2, n2 = run_session(c, app, room)
        _, ru, _ = run_session(c, app, "998", strategy="dk")   # a stranger at a room nobody lives in
        assert r2["outcome"] == "HUMAN" and n2 >= 3          # the session ran like any other
        assert without_call_id(r2) == without_call_id(ru)     # byte for byte the same screen (but the call id)
        assert not any(k.startswith("granted") for k in porter.kinds)   # no key text was even phrased
        row = h.db.session_get(sid2)
        assert "second_key" in row["caps"] and row["outcome"] == "HUMAN"
        assert h.db.key_get(room) == key_before               # the first key stands, nothing new issued
        ho = [d for d in staff_events(app, "handover") if d["sid"] == sid2]
        assert ho and ho[0]["why"] == "second_key" and ho[0]["key_tonight"]["outcome"] == "FULL"
        assert ho[0]["key_tonight"]["issued_at"] == key_before["issued_at"]
        dec = [d for d in staff_events(app, "decision") if d["sid"] == sid2]
        assert dec and "second_key" not in dec[0]["caps"]    # not on the beamer
        assert c.get("/api/events/recent?limit=200").json()["events"]   # (staff view: no token in this app)


def test_second_key_old_setting_gives_a_night_key(client, app):
    h = hemy(app)
    h.engine.second_key = "limited"
    room = desk_guest(client)
    run_session(client, app, room)
    h.db.clear_used(h.hotel.in_house_by_room(room)["stay_id"])
    sid, r, _ = run_session(client, app, room)
    assert r["outcome"] == "LIMITED" and "second_key" not in h.db.session_get(sid)["caps"]


def test_second_try_after_no_key_is_unchanged(client, app):
    h = hemy(app)
    room = desk_guest(client)
    _, r1, _ = play(client, app, room, "dk")
    assert r1["outcome"] == "HUMAN" and h.db.key_get(room) is None
    h.db.clear_used(h.hotel.in_house_by_room(room)["stay_id"])
    sid, r2, _ = run_session(client, app, room)
    assert r2["outcome"] == "LIMITED" and "second_session_max_limited" in h.db.session_get(sid)["caps"]


def test_key_from_an_earlier_night_does_not_count(client, app, clock):
    h = hemy(app)
    room = desk_guest(client, nights=3)
    run_session(client, app, room)
    clock.offset_min += 24 * 60                      # the next hotel night
    client.post("/api/staff/reset", json={"room": room, "templates": True})
    _, r, _ = run_session(client, app, room)
    assert r["outcome"] == "FULL"


# ====================================================================== S3: limits that punish everyone
def test_three_failed_sessions_pause_then_self_service_comes_back(client, app, clock):
    h = hemy(app)
    room = desk_guest(client)
    for rm in ("991", "992", "993"):
        play(client, app, rm, "dk")
    rep = client.get("/api/staff/report").json()
    assert rep["locked"] is True and rep["counters"]["paused_until"] and rep["counters"]["lock_mode"] == "alert"
    alerts = staff_events(app, "alert")
    assert [a["kind"] for a in alerts] == ["hotel_pause"] and alerts[0]["minutes"] == 3 and alerts[0]["failed"] == 3
    assert [a["kind"] for a in rep["alerts"]] == ["hotel_pause"]
    sid, r, n = play(client, app, room)              # during the pause: as the stop behaved, no try used
    assert r["outcome"] == "HUMAN" and n == 0 and "global_lock" in h.db.session_get(sid)["caps"]
    assert h.db.counter(room, night_of(app))["sessions"] == 0
    clock.offset_min += 4                            # the pause of 3 minutes is over
    _, r, n = play(client, app, room)
    assert r["outcome"] == "FULL" and n > 0
    assert client.get("/api/staff/report").json()["locked"] is False


def test_pauses_grow_and_the_staff_reset_ends_them(client, app):
    h = hemy(app)
    # (failures counted directly: a real session cannot fail while the pause blocks it)
    # the 3rd, 4th, 5th and 6th failure give 3, 10, 30 and 30 minutes
    now = h.clock.now()
    night = night_of(app)
    for _ in range(6):
        h.engine._count_failure("981", night, now, 0.0, False)
    steps = [a["minutes"] for a in staff_events(app, "alert") if a["kind"] == "hotel_pause"]
    assert steps == [3, 10, 30, 30]
    st = h.engine.hotel_state(night, now)
    assert st["blocked"] and st["paused_until"] == config.iso(now + config.timedelta(minutes=30))
    client.post("/api/staff/reset", json={"room": None})
    st = h.engine.hotel_state(night, now)
    assert not st["blocked"] and st["failed"] == 0 and st["paused_until"] is None


def test_failed_session_with_a_score_above_zero_does_not_count(client, app):
    rooms = [desk_guest(client, first=f"F{i}", participant=f"P1{i}") for i in range(4)]
    h = hemy(app)
    for rm in rooms[:3]:
        sid, r, _ = play(client, app, rm, "first_right")
        assert r["outcome"] == "HUMAN" and h.db.session_get(sid)["score"] > 0
    rep = client.get("/api/staff/report").json()
    assert rep["counters"]["failed_tonight"] == 0 and rep["locked"] is False
    _, r, _ = play(client, app, rooms[3])
    assert r["outcome"] == "FULL"


def test_a_start_without_any_answer_uses_no_try(client, app, clock):
    h = hemy(app)
    room = desk_guest(client)
    stay = h.hotel.in_house_by_room(room)
    sid1, _, _ = play(client, app, room, cancel_after=0)          # cancelled at the first question
    assert h.db.session_get(sid1)["caps"] == ["cancelled", "empty"]
    assert h.db.used_templates(stay["stay_id"]) == set()           # the shown question is not used up
    assert h.db.counter(room, night_of(app))["sessions"] == 0
    sid2 = client.post("/api/lostkey/start", json={"room": room, "lang": "en"}).json()["sid"]
    client.get(f"/api/lostkey/{sid2}/question")
    clock.offset_min += 4                                          # walks away: swept at the next start
    sid, r, n = play(client, app, room)
    assert h.db.session_get(sid2)["caps"] == ["abandoned", "empty"]
    assert r["outcome"] == "FULL" and h.db.session_get(sid)["seq"] == 1
    rep = client.get("/api/staff/report").json()
    assert rep["counters"]["failed_tonight"] == 0 and not staff_events(app, "handover")


def test_repeated_empty_starts_show_the_same_options(client, app):
    """No option list to intersect, and a room nobody lives in looks the same as an occupied one."""
    room = desk_guest(client)
    h = hemy(app)
    seen = {}
    for rm in (room, "997"):
        shown = {}
        for _ in range(12):
            sid = client.post("/api/lostkey/start", json={"room": rm, "lang": "en"}).json()["sid"]
            q = client.get(f"/api/lostkey/{sid}/question").json()
            tid = h.db.session_get(sid)["state"]["current"]["tid"]
            labels = [o["label"] for o in q["options"]]
            assert shown.setdefault(tid, labels) == labels, (rm, tid)
            client.post(f"/api/lostkey/{sid}/cancel")
        seen[rm] = shown
        assert h.db.counter(rm, night_of(app))["sessions"] == 0
    assert 1 <= len(seen[room]) <= 4 and 1 <= len(seen["997"]) <= 4, {k: list(v) for k, v in seen.items()}
    _, r, _ = play(client, app, room)                              # the guest still gets the key
    assert r["outcome"] == "FULL"


def test_parked_options_are_dropped_when_new_facts_arrive(client, app):
    room = desk_guest(client, rich=False)
    h = hemy(app)
    stay = h.hotel.in_house_by_room(room)
    sid = client.post("/api/lostkey/start", json={"room": room, "lang": "en"}).json()["sid"]
    client.get(f"/api/lostkey/{sid}/question")
    tid = h.db.session_get(sid)["state"]["current"]["tid"]
    client.post(f"/api/lostkey/{sid}/cancel")
    assert h.db.park_get(stay["stay_id"], tid)
    client.post("/api/desk/event", json={"type": "minibar", "room": room, "item": "Toblerone"})
    s = dict(h.db.session_get(sid)["state"], _row=h.db.session_get(sid), sid=sid)
    assert h.engine._parked(s, h.bank.templates[tid]) is None and h.db.park_get(stay["stay_id"], tid) is None


def test_empty_starts_for_the_whole_kiosk_alert_and_wait(client, app):
    h = hemy(app)
    for i in range(h.engine.empty_starts_max + 2):
        play(client, app, desk_guest(client, first=f"E{i}", participant=f"P3{i}", rich=False), cancel_after=0)
    alerts = [a for a in staff_events(app, "alert") if a["kind"] == "empty_starts"]
    assert len(alerts) == 1 and alerts[0]["count"] == h.engine.empty_starts_max + 1   # once per window
    now = h.clock.now()
    assert h.engine._empty_start_wait(now) == 0.0      # no pads (tests, tools): never waits
    h.engine.pad_ms = {"start": 1}
    h.engine.empty_wait_s = 5.0
    w1, w2 = h.engine._empty_start_wait(now), h.engine._empty_start_wait(now)
    assert 4.9 < w1 <= 5.0 and 9.9 < w2 <= 10.0       # starts wait in turn
    with pytest.raises(Exception) as e:
        h.engine._empty_start_wait(now)                # a longer queue is refused
    assert getattr(e.value, "status", None) == 429
    h.engine.hotel_lock = "off"                        # off: alerts only, never a wait
    assert h.engine._empty_start_wait(now) == 0.0


def test_room_limit_alert(client, app):
    room = desk_guest(client)
    play(client, app, room, "wrong")
    assert not [a for a in staff_events(app, "alert") if a["kind"] == "room_limit"]
    play(client, app, room, "wrong")
    al = [a for a in staff_events(app, "alert") if a["kind"] == "room_limit"]
    assert len(al) == 1 and al[0]["room"] == room and al[0]["tries"] == 2
    sid, r, n = play(client, app, room)               # the third try: refused as before, and staff hear of it
    assert n == 0 and "room_session_limit" in hemy(app).db.session_get(sid)["caps"]
    assert [d["why"] for d in staff_events(app, "handover") if d["sid"] == sid] == ["room_limit"]


def test_hotel_lock_stop_is_the_old_behaviour(client, app):
    h = hemy(app)
    h.engine.hotel_lock = "stop"
    room = desk_guest(client)
    play(client, app, room, cancel_after=0)
    play(client, app, room, cancel_after=0)
    sid, r, n = play(client, app, room)                # two empty starts used both tries
    assert n == 0 and "room_session_limit" in h.db.session_get(sid)["caps"]
    others = [desk_guest(client, first=f"G{i}", participant=f"P4{i}") for i in range(4)]
    for rm in others[:3]:
        play(client, app, rm, "first_right")           # forgetful guests count too
    sid, r, n = play(client, app, others[3])
    assert n == 0 and "global_lock" in h.db.session_get(sid)["caps"]
    assert client.get("/api/staff/report").json()["counters"]["stopped"] is True


def test_hotel_lock_off_only_alerts(client, app):
    h = hemy(app)
    h.engine.hotel_lock = "off"
    room = desk_guest(client)
    for rm in ("971", "972", "973", "974"):
        play(client, app, rm, "dk")
    assert [a["failed"] for a in staff_events(app, "alert") if a["kind"] == "failed_sessions"] == [3, 4]
    _, r, n = play(client, app, room)
    assert r["outcome"] == "FULL" and n > 0


def test_pause_survives_a_restart(tmp_path):
    clock = HotelClock(30)
    app1 = make_app(tmp_path, clock=clock)
    with TestClient(app1) as c:
        for rm in ("961", "962", "963"):
            play(c, app1, rm, "dk")
    hemy(app1).db.close()
    app2 = make_app(tmp_path, clock=clock)
    with TestClient(app2) as c:
        assert c.get("/api/staff/report").json()["locked"] is True


# ====================================================================== S4: a notice for every key
def test_full_key_sends_the_notice(client, app):
    h = hemy(app)
    room = desk_guest(client)
    sid, r, _ = run_session(client, app, room)
    assert r["outcome"] == "FULL"
    rep = client.get("/api/staff/report").json()
    assert [(o["kind"], o["room"]) for o in rep["outbox"]] == [("was_this_you", room)]
    assert not rep["flags"]                            # no ID check at breakfast for a key until checkout
    assert [d["outcome"] for d in staff_events(app, "notice")] == ["FULL"]
    assert "'Was this you?' notice sent" in rep["report_text"]


def test_full_key_notice_off_is_the_old_behaviour(client, app):
    hemy(app).engine.full_key_notice = False
    room = desk_guest(client)
    run_session(client, app, room)
    assert client.get("/api/staff/report").json()["outbox"] == []


# ====================================================================== S5: booking search
def test_booking_search_queue(tmp_path, monkeypatch):
    make_app(tmp_path)                                  # writes the hotel
    monkeypatch.setattr(api_mod, "FIND_QUEUE_MAX_S", 0.5)
    s = Settings(mode="replay", data_dir=tmp_path / "hotel", state_dir=tmp_path / "s2", pad_ms={"start": 1},
                 find_every_s=0.2)
    app = create_app(s, porter=ReplayPorter(), clock=HotelClock(30))

    async def burst():
        async with app.router.lifespan_context(app):
            tr = httpx.ASGITransport(app=app)
            async with httpx.AsyncClient(transport=tr, base_url="http://testserver") as c:
                rs = await asyncio.gather(*[c.post("/api/checkin/find", json={"query": "Anna"}) for _ in range(6)])
        return sorted(r.status_code for r in rs)
    codes = asyncio.run(burst())
    assert codes.count(200) == 3 and codes.count(429) == 3, codes   # turns at 0, 0.2, 0.4 s; the rest refused


# ====================================================================== S6: settings
def test_settings_from_the_environment(monkeypatch, tmp_path):
    monkeypatch.setenv("HEMY_STATE", str(tmp_path / "st"))
    for k in config.PASS_SETTINGS:
        monkeypatch.delenv(k, raising=False)
    d = Settings.from_env()
    assert (d.second_key, d.hotel_lock, d.pause_steps_min, d.checkin_proof_min, d.checkin_proof_uses) == \
        ("human", "alert", (3, 10, 30), 5, 1)
    assert d.full_key_notice and d.test_switches and d.find_every_s == 2 and d.host_check
    assert d.pass_values() == {k: v.default if k != "HEMY_ALLOWED_HOSTS" else "" for k, v in config.PASS_SETTINGS.items()}
    for k, v in (("HEMY_SECOND_KEY", "limited"), ("HEMY_HOTEL_LOCK", "STOP"), ("HEMY_PAUSE_STEPS_MIN", "2, 5"),
                 ("HEMY_EMPTY_STARTS", "4/5"), ("HEMY_CHECKIN_PROOF_MIN", "30"), ("HEMY_CHECKIN_PROOF_USES", "0"),
                 ("HEMY_FULL_KEY_NOTICE", "off"), ("HEMY_FIND_EVERY_S", "0"), ("HEMY_TEST_SWITCHES", "off"),
                 ("HEMY_ALLOWED_HOSTS", "192.168.1.20:8000")):
        monkeypatch.setenv(k, v)
    o = Settings.from_env()
    assert (o.second_key, o.hotel_lock, o.pause_steps_min, o.empty_starts_max, o.empty_window_min) == \
        ("limited", "stop", (2, 5), 4, 5)
    assert (o.checkin_proof_min, o.checkin_proof_uses, o.full_key_notice, o.find_every_s, o.test_switches) == \
        (30, 0, False, 0, False)
    assert o.allowed_hosts == ("192.168.1.20:8000",) and o.host_check
    monkeypatch.setenv("HEMY_HOTEL_LOCK", "pause-forever")          # a typo never switches a guard off
    monkeypatch.setenv("HEMY_ALLOWED_HOSTS", "*")
    o = Settings.from_env()
    assert o.hotel_lock == "alert" and not o.host_check


def test_staff_settings_route_and_health(tmp_path, monkeypatch):
    app = make_app(tmp_path, staff_token=TOKEN)
    monkeypatch.setenv("HEMY_SECOND_KEYS", "limited")                # a typo: listed by name, never its value
    with TestClient(app) as c:
        assert c.get("/api/staff/settings").status_code == 401
        d = c.get("/api/staff/settings", headers={"X-Hemy-Staff": TOKEN}).json()
        names = [s["name"] for s in d["settings"]]
        assert names == list(config.PASS_SETTINGS)
        # an app built in code has no Host check (like no staff token): it reports HEMY_ALLOWED_HOSTS=*
        assert [s["name"] for s in d["settings"] if s["changed"]] == ["HEMY_ALLOWED_HOSTS"]
        assert {s["name"]: s["value"] for s in d["settings"]}["HEMY_HOTEL_LOCK"] == "alert"
        assert d["not_read"] == ["HEMY_SECOND_KEYS"]
        h = c.get("/api/health").json()
        assert h["test_switches"] is True
        hemy(app).settings.test_switches = False
        assert c.get("/api/health").json()["test_switches"] is False


# ====================================================================== S7: the re-test's low findings
def test_walkins_expire_and_never_block(client, app, clock):
    h = hemy(app)
    refs = [client.post("/api/checkin/walkin", json={"first": f"Wz{i}"}).json()["booking_ref"] for i in range(14)]
    pending = [s for s in h.hotel.fresh().stays if s.get("walk_in") and s["status"] == "booked"]
    assert len(pending) == 10 and h.hotel.stay_by_ref(refs[0]) is None and h.hotel.stay_by_ref(refs[-1])
    assert client.post("/api/checkin/find", json={"query": "Wz13"}).json()["matches"] == []   # not searchable
    clock.offset_min += 16
    client.post("/api/checkin/walkin", json={"first": "Late"})
    left = [s for s in h.hotel.fresh().stays if s.get("walk_in") and s["status"] == "booked"]
    assert [s["guests"][0]["first"] for s in left] == ["Late"]
    client.post("/api/staff/reset", json={"room": None})
    assert not [s for s in h.hotel.fresh().stays if s.get("walk_in") and s["status"] == "booked"]


def test_public_key_end_only_at_seven():
    assert night_key_end("2026-12-05T07:00:00+01:00") == "2026-12-05T07:00:00+01:00"
    assert night_key_end("2026-12-05T11:00:00+01:00") is None and night_key_end(None) is None
    for until, outcome in (("2026-12-05T11:00:00+01:00", "LIMITED"), ("2026-12-07T11:00:00+01:00", "FULL")):
        assert public_view("key_issued", {"room": "501", "valid_until": until, "outcome": outcome}) == \
            {"room": "501", "valid_until": None, "until_checkout": True}
    assert public_view("key_issued", {"room": "501", "valid_until": "2026-12-05T07:00:00+01:00", "outcome": "LIMITED"}) \
        == {"room": "501", "valid_until": "2026-12-05T07:00:00+01:00", "until_checkout": False}
    assert "alert" in EVENT_NAMES and public_view("alert", {"kind": "hotel_pause"}) is None


def test_door_hides_a_night_key_cut_at_the_departure_morning(client, app):
    h = hemy(app)
    room = desk_guest(client)
    now = h.clock.now()
    h.db.key_issue(room, config.iso(now + config.timedelta(hours=2)), "LIMITED", "x", config.iso(now))
    d = client.get(f"/api/door/{room}").json()
    end = config.parse_ts(config.iso(now + config.timedelta(hours=2)))
    if (end.hour, end.minute) != (7, 0):
        assert d == {"room": room, "state": "open", "valid_until": None, "until_checkout": True}


def test_host_header_is_checked(tmp_path):
    make_app(tmp_path)
    s = Settings(mode="replay", data_dir=tmp_path / "hotel", state_dir=tmp_path / "s2", pad_ms={}, host_check=True,
                 allowed_hosts=("192.168.1.20:8071",))
    app = create_app(s, porter=ReplayPorter(), clock=HotelClock(30))
    with TestClient(app, base_url="http://127.0.0.1:8071") as c:
        for host, code in (("127.0.0.1:8071", 200), ("localhost:8071", 200), ("[::1]:8071", 200),
                           ("192.168.1.20:8071", 200), ("rebind.example:8071", 400), ("127.0.0.1:9999", 400),
                           ("localhost", 400)):
            r = c.get("/api/health", headers={"Host": host})
            assert r.status_code == code, (host, r.text)
        r = c.post("/api/lostkey/handover", json={"lang": "en"}, headers={"Host": "evil:8071", "Origin": "http://evil:8071"})
        assert r.status_code == 400 and r.json()["error"] == "bad_host"


def test_nan_and_infinity_are_refused(client, app):
    room = desk_guest(client)
    sid = client.post("/api/lostkey/start", json={"room": room, "lang": "en"}).json()["sid"]
    q = client.get(f"/api/lostkey/{sid}/question").json()
    ct = {"content-type": "application/json"}
    for body in ('{"qid": "%s", "option_id": "dk", "response_ms": Infinity}' % q["qid"],
                 '{"qid": "%s", "option_id": "dk", "response_ms": 1e400}' % q["qid"],
                 '{"qid": "%s", "option_id": "dk", "response_ms": NaN}' % q["qid"]):
        r = client.post(f"/api/lostkey/{sid}/answer", content=body, headers=ct)
        assert r.status_code == 400 and r.json()["error"] == "invalid_json", body
    for path, body in (("/api/checkin/walkin", '{"first": "A", "nights": -Infinity}'),
                       ("/api/desk/checkin", '{"first": "A", "nights": NaN}')):
        assert client.post(path, content=body, headers=ct).status_code == 400
    assert client.post("/api/checkin/walkin", content='{"first": "B", "nights": 1e300}', headers=ct).status_code == 200


def test_stage_folder_address(client):
    for path in ("/static/stage", "/static/stage/"):
        r = client.get(path, follow_redirects=False)
        assert r.status_code == 307 and r.headers["location"] == "/static/stage/index.html"


# ====================================================================== S8: desk rooms on floors 5-9
def test_desk_and_walkin_rooms_on_floors_five_to_nine(client, app):
    floors = [int(desk_guest(client, first=f"D{i}", participant=f"P6{i}", rich=False)[0]) for i in range(12)]
    w = client.post("/api/checkin/walkin", json={"first": "Walk"}).json()
    cid = client.post("/api/checkin/start", json={"booking_ref": w["booking_ref"]}).json()["cid"]
    room = client.post(f"/api/checkin/{cid}/confirm", json={"registration": {"surname": "X", "given_names": "Y"},
                                                            "notice_ack": True}).json()["room"]
    assert all(f >= 5 for f in floors + [int(room[0])]), (floors, room)
