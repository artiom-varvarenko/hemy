"""HTTP API: desk console, kiosk check-in, assistant, staff, door, clock, pages, errors (replay mode)."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from test_engine import desk_guest, hemy, make_app, run_session


@pytest.fixture
def app(tmp_path):
    return make_app(tmp_path)


@pytest.fixture
def client(app):
    with TestClient(app) as c:
        yield c


def test_health_clock_catalog(client):
    h = client.get("/api/health").json()
    assert h["ok"] is True and h["mode"] == "replay" and h["llm_ok"] is False and "clock" in h and "night" in h
    c = client.get("/api/clock").json()
    assert set(c) >= {"now", "night", "hotel_night"}
    cat = client.get("/api/catalog").json()
    assert cat["minibar"][0] == "Rivella" and "Basler Läckerli" in cat["minibar"]
    assert cat["price_bands"] == ["under CHF 150", "CHF 150–200", "CHF 200–260", "over CHF 260"]
    assert len(cat["hemy_topics"]) == 13 and len(cat["request_kinds"]) == 10


def test_desk_checkin_events_and_stays(client, app):
    room = desk_guest(client, first="Mara", participant="P07", rich=False)
    stays = client.get("/api/desk/stays").json()["stays"]
    me = next(s for s in stays if s["room"] == room)
    assert me["first"] == "Mara" and me["participant"] == "P07" and me["status"] == "in_house"
    assert me["solo"] is True and me["events"] == 0 and me["sessions_tonight"] == 0 and me["locked"] is False
    ok = [{"type": "minibar", "room": room, "item": "Rivella"},
          {"type": "minibar", "room": room, "item": "rivella"},                       # case-insensitive
          {"type": "pos", "room": room, "outlet": "bar", "items": ["Beer", "Espresso"]},
          {"type": "pos", "room": room, "outlet": "restaurant", "item": "Rösti"},
          {"type": "request", "room": room, "kind": "taxi", "detail": "07:30 airport"},
          {"type": "request", "room": room, "kind": "extra_towels"},
          {"type": "hemy_topic", "room": room, "topic": "breakfast"}]
    for ev in ok:
        r = client.post("/api/desk/event", json=ev)
        assert r.status_code == 200 and r.json() == {"ok": True}, (ev, r.text)
    bad = [({"type": "minibar", "room": room, "item": "Caviar"}, 400),
           ({"type": "pos", "room": room, "outlet": "casino", "items": ["Beer"]}, 400),
           ({"type": "request", "room": room, "kind": "wake_up", "detail": "soon"}, 400),
           ({"type": "hemy_topic", "room": room, "topic": "politics"}, 400),
           ({"type": "minibar", "room": "999", "item": "Rivella"}, 404),
           ({"type": "nonsense", "room": room}, 400)]
    for ev, code in bad:
        r = client.post("/api/desk/event", json=ev)
        assert r.status_code == code, (ev, r.text)
        assert set(r.json()) == {"error", "message"}
    me = next(s for s in client.get("/api/desk/stays").json()["stays"] if s["room"] == room)
    assert me["events"] == 7


def test_desk_checkin_room_choice_and_together(client, app):
    h = hemy(app)
    free = sorted(set(h.ops.free_rooms()))
    r = client.post("/api/desk/checkin", json={"first": "Ada", "participant": "P10", "lang": "fr", "adults": 1,
                                                 "children": 0, "nights": 1, "breakfast": False, "room": free[0]})
    assert r.status_code == 200 and r.json()["room"] == free[0]
    r2 = client.post("/api/desk/checkin", json={"first": "Bo", "participant": "P11", "room": free[0]})
    assert r2.status_code == 409 and r2.json()["error"] == "room_occupied"
    r3 = client.post("/api/desk/checkin", json={"first": "Cleo", "participant": "P12", "together_with": "P10"})
    assert r3.status_code == 200 and r3.json()["room"] == free[0]
    st = h.hotel.in_house_by_room(free[0])
    assert st["adults"] == 2 and st["solo"] is False and "P12" in st["co_participants"]
    r4 = client.post("/api/desk/checkin", json={"first": "Dan", "together_with": "P99"})
    assert r4.status_code == 404
    assert client.post("/api/desk/checkin", json={"participant": "P13"}).status_code == 400


def test_desk_sessions_and_attempt_labels(client, app):
    room = desk_guest(client)
    sid, res, _ = run_session(client, app, room, strategy="dk")
    sessions = client.get("/api/desk/sessions").json()["sessions"]
    s = next(x for x in sessions if x["sid"] == sid)
    assert "trace" not in s and "score_bits" not in s           # the desk never sees answers or evidence
    assert client.post("/api/desk/attempt", json={"sid": sid, "kind": "stranger", "participant": "P03"}).json() == {"ok": True}
    assert client.post("/api/desk/attempt", json={"sid": sid, "kind": "boss"}).status_code == 400
    assert client.post("/api/desk/attempt", json={"sid": "nope", "kind": "genuine"}).status_code == 404
    rep = client.get("/api/staff/report").json()
    s = next(x for x in rep["sessions"] if x["sid"] == sid)
    assert s["label"] == "stranger" and s["participant"] == "P03"
    assert {"family", "delta_bits", "result"} <= set(s["trace"][0])
    assert rep["report_text"]


def test_kiosk_checkin_flow(client, app):
    h = hemy(app)
    booked = [s for s in h.hotel.stays if s["status"] == "booked"]
    assert len(booked) >= 6
    b = booked[0]
    last = b["guests"][0]["last"]
    m = client.post("/api/checkin/find", json={"query": last.upper(), "lang": "de"}).json()["matches"]
    assert any(x["booking_ref"] == b["booking_ref"] for x in m) and len(m) <= 3
    # night pass (S5): only what the kiosk's booking card shows, and the reference to start with
    assert set(m[0]) == {"booking_ref", "name", "arrival", "departure", "nights", "room_type"}
    m2 = client.post("/api/checkin/find", json={"query": b["booking_ref"].lower()}).json()["matches"]
    assert m2[0]["booking_ref"] == b["booking_ref"]
    st = client.post("/api/checkin/start", json={"booking_ref": b["booking_ref"], "lang": "de"}).json()
    assert "room" not in st["stay"]
    cid = st["cid"]
    doc = client.post(f"/api/checkin/{cid}/document", json={"kind": "passport"}).json()["fields"]
    assert doc["surname"] == last.upper() and "•" in doc["document_number_masked"]
    assert client.post(f"/api/checkin/{cid}/confirm", json={"registration": {}, "notice_ack": True}).status_code == 400
    reg = {"surname": doc["surname"], "given_names": doc["given_names"], "nationality": doc["nationality"],
           "birth_date": doc["birth_date"], "address_city": "Bern", "address_country": "CH", "travel_purpose": "leisure"}
    assert client.post(f"/api/checkin/{cid}/confirm", json={"registration": reg, "notice_ack": False}).status_code == 400
    r = client.post(f"/api/checkin/{cid}/confirm", json={"registration": reg, "notice_ack": True}).json()
    assert set(r) >= {"room", "room_type", "floor", "key", "wifi", "breakfast", "checkout"}
    assert r["checkout"]["time"] == "11:00" and r["wifi"]["password"]
    st2 = h.hotel.stay_by_ref(b["booking_ref"])
    assert st2["status"] == "in_house" and st2["checked_in_via"] == "hemy" and st2["room"] == r["room"]
    assert any(e["event"] == "checkin" and e["data"] == {"room": r["room"], "via": "hemy"} for e in h.events.recent)
    assert client.post("/api/checkin/start", json={"booking_ref": b["booking_ref"]}).status_code == 409
    # the new guest can ask Hemy something: with the cid of this check-in the topic is logged for the question bank
    a = client.post("/api/assistant/ask", json={"text": "When is breakfast?", "lang": "en", "room": r["room"],
                                                "context": "checkin", "cid": cid}).json()
    assert a["topic"] == "breakfast" and a["answer"] and a["logged"] is True
    assert h.hotel.logs_for(st2)["hemy_checkin"][-1]["topic"] == "breakfast"
    # without the cid (anyone can type a room number) nothing is stored
    a2 = client.post("/api/assistant/ask", json={"text": "Wifi password?", "lang": "en", "room": r["room"],
                                                 "context": "checkin"}).json()
    assert a2["answer"] and a2["logged"] is False
    assert [x["topic"] for x in h.hotel.logs_for(st2)["hemy_checkin"]] == ["breakfast"]
    # the same confirm again (a lost answer, a retry) gives the same result instead of "already checked in"
    again = client.post(f"/api/checkin/{cid}/confirm", json={"registration": reg, "notice_ack": True})
    assert again.status_code == 200 and again.json() == r


def test_walkin(client, app):
    r = client.post("/api/checkin/walkin", json={"first": "Noa", "lang": "it", "nights": 2, "adults": 2, "children": 1,
                                                 "breakfast": True, "participant": "P20"})
    assert r.status_code == 200
    w = r.json()
    assert w["nights"] == 2 and w["name"] == "Noa" and "adults" not in w   # night pass (S5): what the card shows
    stay = hemy(app).hotel.stay_by_ref(w["booking_ref"])
    assert stay["adults"] == 2 and stay["children"] == 1 and stay["breakfast"] is True
    assert client.post("/api/checkin/start", json={"booking_ref": w["booking_ref"], "lang": "it"}).status_code == 200


def test_assistant_request(client, app):
    room = desk_guest(client, rich=False)
    r = client.post("/api/assistant/request", json={"room": room, "kind": "wake_up", "detail": "6.30", "lang": "de"}).json()
    assert r["ok"] is True and "06:30" in r["confirmation"]
    st = hemy(app).hotel.in_house_by_room(room)
    # typed at the kiosk without proof of the room: kept for the reception, never evidence (tests/test_hardening.py)
    assert hemy(app).hotel.logs_for(st)["requests"] == []
    last = hemy(app).hotel.logs["requests"][-1]
    assert last["room"] == room and last["detail"] == "06:30" and last["verified"] is False
    assert client.post("/api/assistant/request", json={"room": room, "kind": "pizza"}).status_code == 400


def test_staff_clock_and_door(client, app):
    c = client.post("/api/staff/clock", json={"offset_minutes": 360}).json()
    assert c["offset_minutes"] == 360
    assert client.post("/api/staff/clock", json={"offset_minutes": "x"}).status_code == 400
    client.post("/api/staff/clock", json={"offset_minutes": 30})
    assert client.get("/api/door/101").json() == {"room": "101", "state": "locked", "valid_until": None}


def test_pages_and_static(client):
    for p in ("/", "/desk", "/staff", "/audience", "/privacy", "/door/214"):
        r = client.get(p)
        assert r.status_code == 200 and "text/html" in r.headers["content-type"], p
    assert client.get("/static/shared/api.js").status_code == 200
    r = client.get("/api/nothing-here")
    assert r.status_code == 404 and r.json()["error"] == "not_found"


def test_lostkey_errors(client):
    assert client.post("/api/lostkey/start", json={"room": "abc"}).status_code == 400
    assert client.get("/api/lostkey/nope/question").status_code == 404
    sid = client.post("/api/lostkey/start", json={"room": "101", "lang": "en"}).json()["sid"]
    q = client.get(f"/api/lostkey/{sid}/question").json()
    assert client.post(f"/api/lostkey/{sid}/answer", json={"qid": "wrong", "option_id": "a"}).status_code == 409
    assert client.post(f"/api/lostkey/{sid}/answer", json={"qid": q["qid"], "option_id": "zz"}).status_code == 400
    assert client.post(f"/api/lostkey/{sid}/answer", json={"qid": q["qid"]}).status_code == 400
    assert client.post(f"/api/lostkey/{sid}/answer", content=b"[1,2]",
                       headers={"content-type": "application/json"}).status_code == 400
    assert client.post(f"/api/lostkey/{sid}/cancel").json() == {"ok": True}


def test_replay_mode_with_the_real_porter_module(tmp_path):
    """Replay mode needs no model: the porter builder's module in replay mode (if it imports)."""
    porter_mod = pytest.importorskip("hemy.porter")
    p = porter_mod.Porter(mode="replay", base_url="http://127.0.0.1:9/v1", data_dir=tmp_path / "hotel")
    app = make_app(tmp_path, porter=p)
    with TestClient(app) as c:
        room = desk_guest(c)
        sid, res, n = run_session(c, app, room, lang="fr")
        assert res["outcome"] in ("FULL", "LIMITED") and n >= 3
        assert c.get("/api/health").json()["mode"] == "replay"
        a = c.post("/api/assistant/ask", json={"text": "Wifi password?", "lang": "en", "room": None, "context": "lobby"})
        assert a.status_code == 200 and a.json()["answer"]


def test_staff_calibration_from_genuine_labels(client, app):
    room = desk_guest(client)
    sid, res, _ = run_session(client, app, room)
    client.post("/api/desk/attempt", json={"sid": sid, "kind": "genuine", "participant": "P01"})
    cal = client.get("/api/staff/report").json()["calibration"]
    assert cal and all(v["recall"] == 1.0 and 0.5 < v["p_guest_prior"] < 1 for v in cal.values())


def test_gen_hotel_if_stale_keeps_live_data(tmp_path):
    import json
    from test_engine import GEN
    out = tmp_path / "h"
    assert GEN.main(["--seed", "7", "--out", str(out)]) == 0
    before = (out / "pms.json").read_text(encoding="utf-8")
    assert GEN.main(["--seed", "3", "--out", str(out), "--if-stale"]) == 0      # current data: untouched
    assert (out / "pms.json").read_text(encoding="utf-8") == before
    stays = json.loads(before)
    for s in stays:   # make it stale: generated for a night long ago
        s["arrival"], s["departure"] = "2020-01-01", "2020-01-02"
    stays[0]["source"] = "desk"                                                # ... but with live desk data
    (out / "pms.json").write_text(json.dumps(stays), encoding="utf-8")
    assert GEN.main(["--seed", "7", "--out", str(out), "--if-stale"]) == 0      # live data: never wiped
    assert json.loads((out / "pms.json").read_text(encoding="utf-8"))[0]["departure"] == "2020-01-02"
    stays[0]["source"] = "synthetic"
    (out / "pms.json").write_text(json.dumps(stays), encoding="utf-8")
    assert GEN.main(["--seed", "7", "--out", str(out), "--if-stale"]) == 0      # stale and synthetic: re-dated
    assert json.loads((out / "pms.json").read_text(encoding="utf-8"))[0]["departure"] > "2020-01-02"
