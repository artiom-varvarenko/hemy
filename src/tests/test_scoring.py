"""Scoring changes of the night pass of Fri 4 Dec 2026 (docs/night/SCORING.md), one test per change and setting.

Every change that alters what a guest gets sits behind a setting whose other value gives the evening's
behaviour; each test checks the new default and, where it matters, the old value.
"""
from __future__ import annotations

import asyncio
import math
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from hemy.config import FULL_AT, HUMAN_AT, LIMITED_AT, MAX_QUESTIONS
from hemy.engine import SCHEDULE_TEMPLATES, STAY_FACT_FAMILIES, ReplayPorter
from hemy.questions import Ctx, universe

from test_engine import desk_guest, hemy, make_app, true_option

NIGHT_SETTINGS = ("HEMY_REMARKS", "HEMY_FULL_NEEDS_STAY_FACT", "HEMY_SCHEDULE_AT_BITS", "HEMY_EXCLUDES",
                  "HEMY_LONG_STAY_CHECKOUT", "HEMY_LISTENER_DK", "HEMY_RANK", "HEMY_BREAKFAST", "HEMY_EXTRA_QUESTIONS",
                  "HEMY_KEY_NEEDS_STAY_FACT")


@pytest.fixture(autouse=True)
def defaults(monkeypatch):
    """Every test starts from the defaults, whatever the shell has set."""
    for k in NIGHT_SETTINGS:
        monkeypatch.delenv(k, raising=False)


@pytest.fixture
def app(tmp_path):
    return make_app(tmp_path)


@pytest.fixture
def client(app):
    with TestClient(app) as c:
        yield c


def state(app, sid):
    return hemy(app).db.session_get(sid)["state"]


def start(client, room, lang="en"):
    sid = client.post("/api/lostkey/start", json={"room": room, "lang": lang}).json()["sid"]
    q = client.get(f"/api/lostkey/{sid}/question").json()
    return sid, q


def ctx_of(app):
    h = hemy(app)
    return Ctx(h.hotel, h.clock.now())


# ------------------------------------------------------------------------- Q1 (F6): a remark is an answer
def test_remark_about_a_used_service_scores_once_as_wrong(client, app):
    room = desk_guest(client)            # one adult; minibar, bar order, wake-up call and a Hemy topic on record
    sid, q = start(client, room)
    before = state(app, sid)["score"]
    r = client.post(f"/api/lostkey/{sid}/say", json={"text": "I didn't use the minibar"}).json()
    assert r["lowered"] is False
    st = state(app, sid)
    rem = [x for x in st["trace"] if x.get("remark")]
    assert len(rem) == 1 and rem[0]["tid"] == "remark:minibar" and rem[0]["result"] == "wrong"
    assert rem[0]["delta_bits"] < 0 and st["score"] == pytest.approx(before + rem[0]["delta_bits"], abs=1e-3)
    assert "skip_family:minibar" in st["remarks"]
    # said again: no second penalty
    client.post(f"/api/lostkey/{sid}/say", json={"text": "really, I never touched the minibar"})
    assert len([x for x in state(app, sid)["trace"] if x.get("remark")]) == 1
    # the family is skipped from now on
    fams = []
    q = r["next"]
    while not q.get("done"):
        fams.append(state(app, sid)["current"]["family"])
        q = client.post(f"/api/lostkey/{sid}/answer", json={"qid": q["qid"], "option_id": true_option(app, sid)}).json()["next"]
    assert "minibar" not in fams[1:], fams
    # staff see it as a remark; the guest's side has no trace at all
    row = hemy(app).db.session_get(sid)
    staff_view = hemy(app).engine.session_view(row, staff=True)
    assert [x["remark"] for x in staff_view["trace"]].count(True) == 1 and staff_view["trace"][0]["remark"] is True
    assert "trace" not in hemy(app).engine.session_view(row, staff=False)


def test_remark_about_an_unused_service_skips_it_without_score(client, app):
    room = desk_guest(client)            # no restaurant on record
    sid, q = start(client, room)
    client.post(f"/api/lostkey/{sid}/say", json={"text": "I did not eat in the restaurant"})
    st = state(app, sid)
    assert st["score"] == 0 and not [x for x in st["trace"] if x.get("remark")]
    assert st["remarks"] == ["skip_family:restaurant"]


def test_at_most_two_remarks_act(client, app):
    room = desk_guest(client)
    sid, q = start(client, room)
    for text in ("I didn't eat in the restaurant", "I never ordered room service", "I didn't use the minibar"):
        client.post(f"/api/lostkey/{sid}/say", json={"text": text})
    st = state(app, sid)
    assert st["remarks"] == ["skip_family:restaurant", "skip_family:room_service"]
    assert st["score"] == 0 and not [x for x in st["trace"] if x.get("remark")]   # the third one is ignored


def test_typed_answer_about_the_question_on_screen_is_not_a_remark(client, app):
    room = desk_guest(client)
    sid, q = start(client, room)
    fam = state(app, sid)["current"]["family"]
    word = {"minibar": "minibar", "bar": "bar", "restaurant": "restaurant", "room_service": "room service"}.get(fam)
    if word is None:
        pytest.skip(f"first question is about {fam}")
    client.post(f"/api/lostkey/{sid}/answer", json={"qid": q["qid"], "free_text": f"I did not use the {word}"})
    st = state(app, sid)
    assert st["remarks"] == [] and st["score"] == 0


def test_remark_filter_setting_gives_the_old_rule(client, app, monkeypatch):
    monkeypatch.setenv("HEMY_REMARKS", "filter")
    room = desk_guest(client)
    sid, q = start(client, room)
    for text in ("I didn't use the minibar", "I didn't go to the bar", "I didn't eat in the restaurant"):
        client.post(f"/api/lostkey/{sid}/say", json={"text": text})
    st = state(app, sid)
    assert st["score"] == 0 and not [x for x in st["trace"] if x.get("remark")]
    assert st["remarks"] == ["skip_family:minibar", "skip_family:bar", "skip_family:restaurant"]


def test_remark_weight_is_a_wrong_answer_of_a_two_option_question(app):
    h = hemy(app)
    ctx = ctx_of(app)
    st = next(s for s in h.hotel.in_house() if s.get("room"))
    for fam in ("minibar", "bar", "restaurant", "room_service", "charges", "requests", "hemy", "booking"):
        w, ps = h.bank.remark_weight(fam, st, ctx)
        assert 0.5 <= ps <= 0.99
        # a wrong answer to "did you use it?" (yes = the truth): log2(0.1 / (1 - p_stranger)), never above 0 and
        # never below log2(0.1 / 0.5), like the wrong answer of any two-option question of the bank
        assert math.log2(0.1 / 0.5) - 1e-9 <= w <= 0
        assert w == pytest.approx(min(0.0, math.log2(0.1 / (1 - ps))))
    assert h.bank.family_use("room", st, h.hotel.logs_for(st)) is None   # nothing a remark could be checked on


# ------------------------------------------------------------------------- Q2 (F7): FULL needs a stay fact
def test_full_needs_a_right_answer_about_the_stay(app, monkeypatch):
    e = hemy(app).engine
    booking_only = {"trace": [{"family": "booking", "result": "right"}, {"family": "room", "result": "right"},
                              {"family": "minibar", "result": "wrong"}]}
    with_fact = {"trace": [{"family": "booking", "result": "right"}, {"family": "bar", "result": "right"}]}
    assert e._full_or_capped(booking_only) == ("LIMITED", ["no_stay_fact"])
    assert e._full_or_capped(with_fact) == ("FULL", [])
    assert {"minibar", "bar", "restaurant", "room_service", "charges", "requests", "hemy"} == STAY_FACT_FAMILIES
    monkeypatch.setenv("HEMY_FULL_NEEDS_STAY_FACT", "off")
    assert e._full_or_capped(booking_only) == ("FULL", [])


@pytest.mark.parametrize("setting,outcome", [(None, "LIMITED"), ("off", "FULL")])
def test_booking_facts_alone_give_a_night_key(client, app, monkeypatch, setting, outcome):
    """A session past the FULL bar on booking answers alone (white box: the score is set just under the bar and
    the open question is answered right, or 'I don't know' when it is about the stay) ends LIMITED with the cap
    the staff view shows; with the setting off it ends FULL, as in the evening."""
    if setting:
        monkeypatch.setenv("HEMY_FULL_NEEDS_STAY_FACT", setting)
    e = hemy(app).engine
    room = desk_guest(client)
    sid, q = start(client, room)
    s = e._load(sid)
    s["score"] = FULL_AT + 0.5
    s["trace"] = [{"n": 0, "tid": "price_band", "family": "booking", "result": "right", "delta_bits": FULL_AT + 0.5,
                   "score_bits": FULL_AT + 0.5, "k": 4, "p_stranger": 0.25, "response_ms": 1500}]
    e._save(s)
    cur = state(app, sid)["current"]
    oid = "dk" if cur["family"] in STAY_FACT_FAMILIES else cur["true_ids"][0]
    r = client.post(f"/api/lostkey/{sid}/answer", json={"qid": q["qid"], "option_id": oid}).json()["next"]
    assert r["outcome"] == outcome
    caps = hemy(app).db.session_get(sid)["caps"]
    assert ("no_stay_fact" in caps) == (outcome == "LIMITED")


@pytest.mark.parametrize("score,outcome_off", [(FULL_AT + 0.5, "LIMITED"), (LIMITED_AT + 0.5, "LIMITED")])
def test_every_key_needs_a_stay_fact_when_switched_on(client, app, monkeypatch, score, outcome_off):
    """HEMY_KEY_NEEDS_STAY_FACT=on (a proposal, off by default): a session past the FULL bar, or ending past the
    night-key bar, on booking answers alone ends with the night manager, cap "no_stay_fact" for staff only; the
    guest's screen is the plain night-manager end. Off: the night key, as without the switch."""
    for on in (False, True):
        if on:
            monkeypatch.setenv("HEMY_KEY_NEEDS_STAY_FACT", "on")
        e = hemy(app).engine
        room = desk_guest(client)
        sid, q = start(client, room)
        s = e._load(sid)
        s["score"] = score
        s["n"] = MAX_QUESTIONS if score < FULL_AT else s["n"]          # the night-key case ends after this answer
        s["trace"] = [{"n": 0, "tid": "price_band", "family": "booking", "result": "right", "delta_bits": score,
                       "score_bits": score, "k": 4, "p_stranger": 0.25, "response_ms": 1500}]
        e._save(s)
        cur = state(app, sid)["current"]
        oid = "dk" if cur["family"] in STAY_FACT_FAMILIES else cur["true_ids"][0]
        r = client.post(f"/api/lostkey/{sid}/answer", json={"qid": q["qid"], "option_id": oid}).json()["next"]
        assert r.get("done"), r
        caps = hemy(app).db.session_get(sid)["caps"]
        if on:
            assert r["outcome"] == "HUMAN" and r["key"] is None and "no_stay_fact" in caps
            assert "caps" not in r and "no_stay_fact" not in str(r)
        else:
            assert r["outcome"] == outcome_off


def test_nothing_is_not_a_stay_fact(client, app):
    """'I charged nothing to my room' and 'I took nothing from the minibar' are the easiest guesses of a first
    evening: a right answer of that kind does not open the FULL key (white box: a crafted open question)."""
    e = hemy(app).engine
    room = desk_guest(client)
    sid, q = start(client, room)
    for value, fact in (("ch:none", False), ("ch:bar", True)):
        s = e._load(sid)
        cur = dict(s["current"], tid="charges_where", family="charges", true_ids=["a"], w_right=1.0, w_wrong=-1.0,
                   options=[{"id": "a", "value": value}, {"id": "b", "value": "ch:restaurant"}])
        s["current"] = cur
        e._save(s)
        r = client.post(f"/api/lostkey/{sid}/answer", json={"qid": cur["qid"], "option_id": "a"}).json()
        entry = state(app, sid)["trace"][-1]
        assert entry["result"] == "right" and entry["stay_fact"] is fact
        if r["next"].get("done"):
            break
    assert e._full_or_capped({"trace": [dict(entry, stay_fact=False)]}) == ("LIMITED", ["no_stay_fact"])
    assert e._full_or_capped({"trace": [{"family": "charges", "result": "right"}]}) == ("FULL", [])   # older entry


# ------------------------------------------------------------------------- Q3 (F5): schedule questions by score
def test_schedule_questions_open_at_the_score_bar(app, monkeypatch):
    e = hemy(app).engine
    right_low = {"score": 3.2, "trace": [{"result": "right"}]}
    high = {"score": 6.0, "trace": [{"result": "right"}, {"result": "right"}]}
    assert not e._schedule_open(right_low) and e._schedule_open(high)
    monkeypatch.setenv("HEMY_SCHEDULE_AT_BITS", "right")       # the evening's rule
    assert e._schedule_open(right_low) and not e._schedule_open({"score": 0.0, "trace": []})
    monkeypatch.setenv("HEMY_SCHEDULE_AT_BITS", "never")
    assert not e._schedule_open(high)
    monkeypatch.setenv("HEMY_SCHEDULE_AT_BITS", "4")
    assert e._schedule_open({"score": 4.0, "trace": []}) and not e._schedule_open(right_low)


def test_schedule_questions_never_before_the_bar(client, app):
    """Every schedule question any session was shown came at a score of at least the bar; the guest still meets
    them once the score is there."""
    h = hemy(app)
    shown_at = []
    for i in range(8):
        room = desk_guest(client, first=f"S{i}", participant=f"Q{i:02d}", rich=False)
        for ev in ({"type": "request", "room": room, "kind": "wake_up", "detail": "06:45"},
                   {"type": "request", "room": room, "kind": "taxi", "detail": "08:00 airport"}):
            assert client.post("/api/desk/event", json=ev).status_code == 200
        sid, q = start(client, room)
        while not q.get("done"):
            st = state(app, sid)
            if st["current"]["tid"] in SCHEDULE_TEMPLATES:
                prev = [x for x in st["trace"] if not x.get("remark")]
                shown_at.append(prev[-1]["score_bits"] if prev else 0.0)
            oid = st["current"]["true_ids"][0] if i % 2 else "dk"
            q = client.post(f"/api/lostkey/{sid}/answer", json={"qid": q["qid"], "option_id": oid}).json()["next"]
        client.post("/api/staff/reset", json={})
    assert all(s >= 6.0 - 1e-6 for s in shown_at), shown_at


# ------------------------------------------------------------------------- Q4 (F13, F5): exclusions
def test_exclusions_work_both_ways_and_across_sessions(app, monkeypatch):
    b = hemy(app).bank
    assert {"bar_item", "bar_time", "room_service_item", "restaurant_dish"} <= b.blocked_by({"charges_where"})
    assert "charges_where" in b.blocked_by({"bar_item"})
    assert SCHEDULE_TEMPLATES <= b.blocked_by({"request_kind"})
    assert "request_kind" in b.blocked_by(set(), {"wakeup_time"})       # this session
    assert "request_kind" in b.blocked_by({"wakeup_time"}, set())       # an earlier session of the stay
    monkeypatch.setenv("HEMY_EXCLUDES", "session")                      # the evening's rule
    assert b.blocked_by({"charges_where"}, {"charges_where"}) == set()
    assert b.blocked_by({"bar_item"}, set()) == set()
    assert "charges_where" in b.blocked_by({"bar_item"}, {"bar_item"})


def test_second_session_skips_what_the_first_gave_away(client, app):
    """The engine passes the templates of earlier sessions of the stay: a first session's bar question blocks
    charges_where in the second (F13)."""
    h = hemy(app)
    room = desk_guest(client)
    st = next(s for s in h.hotel.in_house() if str(s.get("room")) == str(room))
    h.db.mark_used(st["stay_id"], "bar_item", "earlier", "2026-12-04T22:00:00+01:00")
    sid, q = start(client, room)
    seen = []
    while not q.get("done"):
        seen.append(state(app, sid)["current"]["tid"])
        q = client.post(f"/api/lostkey/{sid}/answer", json={"qid": q["qid"], "option_id": "dk"}).json()["next"]
    assert "charges_where" not in seen and "bar_item" not in seen


def test_a_question_shown_without_an_answer_blocks_its_related_questions(client, app):
    """A question shown in a start without any answer is given back to the stay (the server's parked questions).
    It may come back itself, with its old options, but a related question must not follow it in a later session:
    the bar question would tell whether 'bar' is a right answer to the charges question that comes back."""
    h = hemy(app)
    room = desk_guest(client)
    st = next(s for s in h.hotel.in_house() if str(s.get("room")) == str(room))
    logs, ctx = h.hotel.logs_for(st), ctx_of(app)
    ids = lambda **kw: {c.template.id for c in h.bank.eligible_candidates(st, logs, set(), [], ctx, **kw)}
    free = ids()
    assert {"charges_where", "bar_item"} <= free                  # the desk guest charged at the bar
    after = ids(shown={"charges_where"})
    assert "charges_where" in after and "bar_item" not in after   # it may come back; its relatives may not
    assert "charges_where" not in ids(shown={"bar_item"})         # both ways


def test_the_engine_passes_parked_questions_as_shown(client, app):
    """Where the server parks the question of a start without any answer (HEMY_HOTEL_LOCK alert or off, a change
    of the night pass's server role), the engine must pass the parked templates as `shown`. Skips in a tree without
    parked questions."""
    h = hemy(app)
    if not hasattr(h.db, "park_put"):
        pytest.skip("this tree has no parked questions (the server role's change)")
    room = desk_guest(client)
    st = next(s for s in h.hotel.in_house() if str(s.get("room")) == str(room))
    sid = client.post("/api/lostkey/start", json={"room": room, "lang": "en"}).json()["sid"]
    eng = h.engine
    tids = lambda: {c.template.id for c in eng._candidates(eng._load(sid), ctx_of(app))}   # noqa: E731
    assert {"charges_where", "bar_item"} <= tids()
    h.db.park_put(st["stay_id"], "charges_where", "2026-12-04T22:00:00+01:00", {"fp": 0})
    after = tids()
    assert "charges_where" in after and "bar_item" not in after


# ------------------------------------------------------------------------- Q5 (F12): long stays
def test_no_checkout_question_when_the_departure_is_not_among_the_days_shown(app, monkeypatch):
    h = hemy(app)
    ctx = ctx_of(app)
    st = next(s for s in h.hotel.in_house() if s.get("room") and s.get("departure"))
    logs = h.hotel.logs_for(st)
    t = h.bank.get("checkout_day")
    near = dict(st, departure=(ctx.night + timedelta(days=2)).isoformat())
    far = dict(st, departure=(ctx.night + timedelta(days=9)).isoformat())
    assert h.bank.applies(t, near, logs, ctx) == [f"date:{near['departure']}"]
    assert h.bank.applies(t, far, logs, ctx) == []
    monkeypatch.setenv("HEMY_LONG_STAY_CHECKOUT", "replace")             # the evening's rule
    truths = h.bank.applies(t, far, logs, ctx)
    assert truths == [f"date:{far['departure']}"] and truths[0] in universe(t, ctx, truths)


# ------------------------------------------------------------------------- Q6 (F18): the listener's "I don't know"
class DkListener(ReplayPorter):
    """Records the options the engine gives the listener; answers 'dk' when offered."""

    def __init__(self):
        self.seen = []

    async def label_answer(self, question, options, free_text, lang):
        self.seen.append([o["id"] for o in options])
        if any(o["id"] == "dk" for o in options):
            return {"option_id": "dk", "confidence": 0.9, "raw": "X"}
        return {"option_id": None, "confidence": 0.0, "raw": "NONE"}


def test_listener_gets_dont_know_and_it_scores_zero(tmp_path, monkeypatch):
    porter = DkListener()
    app = make_app(tmp_path, porter=porter)
    with TestClient(app) as c:
        room = desk_guest(c)
        sid, q = start(c, room, lang="de")
        r = c.post(f"/api/lostkey/{sid}/answer", json={"qid": q["qid"], "free_text": "keine Ahnung mehr"}).json()
        assert porter.seen[-1][-1] == "dk"
        assert r["confirm"]["option_id"] == "dk" and r["confirm"]["label"] == "Ich weiss es nicht"
        assert state(app, sid)["score"] == 0 and state(app, sid)["trace"] == []    # nothing scored before the tap
        r = c.post(f"/api/lostkey/{sid}/answer", json={"qid": q["qid"], "option_id": "dk"}).json()
        st = state(app, sid)
        assert st["trace"][-1]["result"] == "dont_know" and st["trace"][-1]["delta_bits"] == 0
        monkeypatch.setenv("HEMY_LISTENER_DK", "off")                    # the evening's rule
        q = r["next"]
        r = c.post(f"/api/lostkey/{sid}/answer", json={"qid": q["qid"], "free_text": "keine Ahnung mehr"}).json()
        assert "dk" not in porter.seen[-1] and "confirm" not in r and r["next"]["retry"] is True


def test_replay_listener_takes_dont_know_only_as_the_whole_phrase():
    p = ReplayPorter()
    opts = [{"id": "a", "label": "Gin tonic"}, {"id": "b", "label": "Whisky"}, {"id": "dk", "label": "I don't know"}]
    run = lambda text: asyncio.run(p.label_answer("What did you order?", opts, text, "en"))["option_id"]   # noqa: E731
    assert run("I know it was the whisky") == "b"
    assert run("I don't know") == "dk"
    de = [{"id": "a", "label": "Gin Tonic"}, {"id": "dk", "label": "Ich weiss es nicht"}]
    assert asyncio.run(p.label_answer("Was?", de, "ich hatte einen Gin Tonic", "de"))["option_id"] == "a"


# ------------------------------------------------------------------------- Q7 (F10): ranking by the average
def test_average_ranking_is_the_same_for_every_stay(app, monkeypatch):
    """HEMY_RANK=average: one value per template for every stay tonight. The default stays "own" (the evening's
    ranking), by the rule of the night pass (docs/night/SCORING.md, Q7)."""
    h = hemy(app)
    ctx = ctx_of(app)
    stays = [s for s in h.hotel.in_house() if s.get("room")]

    def infos():
        out = {}
        for s in stays:
            for c in h.bank.eligible_candidates(s, h.hotel.logs_for(s), set(), [], ctx):
                out.setdefault(c.template.id, set()).add(c.info_bits)
        return out
    own = infos()                                                        # the default: the evening's ranking
    assert any(len(v) > 1 for v in own.values())                         # it varies with the guest's own answer
    monkeypatch.setenv("HEMY_RANK", "average")
    avg = infos()
    assert avg and all(len(v) == 1 for v in avg.values()), {k: v for k, v in avg.items() if len(v) > 1}


# ------------------------------------------------------------------------- Q8 (F9): breakfast last, extra questions
def test_breakfast_only_when_nothing_else_is_left(app, monkeypatch):
    h = hemy(app)
    ctx = ctx_of(app)
    b = h.bank
    for s in [s for s in h.hotel.in_house() if s.get("room")]:
        logs = h.hotel.logs_for(s)
        monkeypatch.setenv("HEMY_BREAKFAST", "normal")
        normal = [c.template.id for c in b.eligible_candidates(s, logs, set(), [], ctx)]
        monkeypatch.delenv("HEMY_BREAKFAST")
        if "breakfast" not in normal or len(normal) < 2:
            continue
        assert "breakfast" not in [c.template.id for c in b.eligible_candidates(s, logs, set(), [], ctx)]
        rest = set(normal) - {"breakfast"}
        assert [c.template.id for c in b.eligible_candidates(s, logs, rest, [], ctx)] == ["breakfast"]
        return
    pytest.skip("no stay with breakfast among several questions")


def test_extra_questions_only_between_the_bars(app, monkeypatch):
    e = hemy(app).engine
    mid = {"n": MAX_QUESTIONS, "score": 2.0, "trace": []}
    assert e._question_limit(mid) == MAX_QUESTIONS + 2                   # the default: 2 (SCORING.md, Q8c)
    monkeypatch.setenv("HEMY_EXTRA_QUESTIONS", "0")
    assert e._question_limit(mid) == MAX_QUESTIONS                       # the evening
    monkeypatch.setenv("HEMY_EXTRA_QUESTIONS", "2")
    assert e._question_limit(mid) == MAX_QUESTIONS + 2
    assert e._question_limit({"n": MAX_QUESTIONS, "score": LIMITED_AT + 0.1, "trace": []}) == MAX_QUESTIONS
    assert e._question_limit({"n": MAX_QUESTIONS, "score": HUMAN_AT, "trace": []}) == MAX_QUESTIONS
    assert e._question_limit({"n": 3, "score": 2.0, "trace": []}) == MAX_QUESTIONS


def test_extra_questions_in_a_session(client, app, monkeypatch):
    room = desk_guest(client)                                            # the default: up to 2 more
    sid, q = start(client, room)
    ns = []
    while not q.get("done"):
        ns.append((q["n"], q["max"]))
        q = client.post(f"/api/lostkey/{sid}/answer", json={"qid": q["qid"], "option_id": "dk"}).json()["next"]
    assert len(ns) == MAX_QUESTIONS + 2 and ns[-1] == (MAX_QUESTIONS + 2, MAX_QUESTIONS + 2), ns
    assert q["outcome"] == "HUMAN"


def test_a_remark_never_ends_the_session_early(client, app):
    """A remark that alone pushes the score under the night-manager bar must not end the session at the next tap
    ('I don't know' never ends a session otherwise): that would tell a stranger that the record shows the service.
    It still counts in the decision at the end."""
    h = hemy(app)
    e = h.engine
    room = desk_guest(client)
    sid, q = start(client, room)
    s = e._load(sid)
    s["score"] = HUMAN_AT + 1.0          # just above the bar after some wrong answers
    s["trace"] = [{"n": 0, "tid": "price_band", "family": "booking", "result": "wrong", "delta_bits": HUMAN_AT + 1.0,
                   "score_bits": HUMAN_AT + 1.0, "k": 4, "p_stranger": 0.25, "response_ms": 1500}]
    e._save(s)
    client.post(f"/api/lostkey/{sid}/say", json={"text": "I didn't use the minibar"})
    st = state(app, sid)
    assert [x for x in st["trace"] if x.get("remark")] and st["score"] <= HUMAN_AT
    r = client.post(f"/api/lostkey/{sid}/answer", json={"qid": q["qid"], "option_id": "dk"}).json()["next"]
    assert not r.get("done"), r                                           # the session goes on
    while not r.get("done"):
        r = client.post(f"/api/lostkey/{sid}/answer", json={"qid": r["qid"], "option_id": "dk"}).json()["next"]
    assert r["outcome"] == "HUMAN"                                        # and the remark counts at the end
