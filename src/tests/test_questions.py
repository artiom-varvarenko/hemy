"""Question bank and weights: recomputed from the hotel's own data (contract section 7, brief acceptance 4)."""
from __future__ import annotations

import math
import random

import pytest

from hemy.config import WEIGHT_CAP, HotelClock
from hemy.i18n import LANGS, banned_terms_in, value_label
from hemy.questions import QuestionBank, Ctx, expected_info, p_stranger, weights

from test_engine import desk_guest, hemy, make_app


@pytest.fixture
def h(tmp_path):
    return hemy(make_app(tmp_path))


def test_bank_loads_about_30_clean_templates():
    b = QuestionBank()
    assert b.problems == []
    assert 28 <= len(b.templates) <= 36
    fams = {t.family for t in b.templates.values()}
    assert {"minibar", "bar", "restaurant", "room_service", "requests", "hemy", "booking", "room"} <= fams
    for t in b.templates.values():
        assert set(t.text) >= set(LANGS), t.id
        assert 2 <= t.options <= 6 and 0.5 < t.p_guest < 1
        assert t.eligible, t.id
        for lang in LANGS:
            assert banned_terms_in(t.text[lang]) == [], (t.id, lang)


def test_banned_check_catches_and_spares():
    assert banned_terms_in("Do you have an allergy?")
    assert banned_terms_in("Haben Sie ein Gebet gesprochen?")
    assert banned_terms_in("Êtes-vous végétarien ?")
    assert not banned_terms_in("Worum haben Sie uns gebeten?")   # 'gebeten' = asked, not prayer
    assert not banned_terms_in("Aperol Spritz")


def test_weights_formula_and_cap():
    r, w = weights(0.9, 0.2)
    assert abs(r - math.log2(0.9 / 0.2)) < 1e-9 and abs(w - math.log2(0.1 / 0.8)) < 1e-9
    r, _ = weights(0.99, 0.01)
    assert r == WEIGHT_CAP
    r, w = weights(0.6, 0.8)            # a guest is less likely right than a stranger: no evidence either way
    assert r == 0 and w == 0
    assert p_stranger("x", [], 5, 10) == pytest.approx(0.2)          # no data: 1/k
    assert p_stranger("x", [["x"]] * 9 + [["y"]], 5, 10) > 0.8        # common answer: near 1


def test_tv_yes_and_minibar_nothing_weigh_about_zero(h):
    """Acceptance test 4: weights recomputed from hotel/* give about 0 for 'TV: yes' and 'minibar: nothing'."""
    b = h.bank
    ctx = Ctx(h.hotel, h.clock.now())
    tv = b.get("room_tv")
    mb = b.get("minibar_any")
    stays = h.hotel.in_house()
    tvw = [b.weight(tv, s, h.hotel.logs_for(s), True, ctx) for s in stays]
    assert max(tvw) < 0.1, tvw
    nothing = [s for s in stays if s.get("solo") and not h.hotel.logs_for(s)["minibar"]]
    assert nothing
    mbw = [b.weight(mb, s, h.hotel.logs_for(s), True, ctx) for s in nothing]
    assert max(mbw) < 0.6, mbw
    # ... while a specific minibar item is worth real evidence
    took = [s for s in stays if s.get("solo") and h.hotel.logs_for(s)["minibar"]]
    if took:
        item = b.get("minibar_item")
        assert max(b.weight(item, s, h.hotel.logs_for(s), True, ctx) for s in took) > 1.5
    # room features are public: never worth asking
    for s in stays[:5]:
        for tid in ("room_view", "room_beds", "room_tv"):
            t = b.get(tid)
            assert b.weight(t, s, h.hotel.logs_for(s), True, ctx) < 0.3


def test_options_true_answer_among_decoys(h):
    b = h.bank
    ctx = Ctx(h.hotel, h.clock.now())
    rng = random.Random(5)
    n = 0
    for s in h.hotel.in_house():
        logs = h.hotel.logs_for(s)
        for c in b.eligible_candidates(s, logs, set(), [], ctx):
            built = b.build_options(c.template, s, logs, rng, ctx)
            assert built, c.template.id
            vals = [o["value"] for o in built["options"]]
            assert len(vals) == len(set(vals))
            assert len(built["true_ids"]) == 1
            assert 2 <= len(vals) <= 6
            if c.template.options >= 4 and c.template.kind not in ("minibar_drink",):
                assert len(vals) >= 4 or c.template.kind.startswith("time:") is False and len(vals) >= 2
            for o in built["options"]:
                for lang in LANGS:
                    lab = value_label(o["value"], lang)
                    assert lab and not banned_terms_in(lab)
            assert 0 <= built["w_right"] <= WEIGHT_CAP and built["w_wrong"] <= 0
            n += 1
    assert n > 50


def test_ordered_layout_truth_position_uniform(h):
    """Times are shown in order; the true time must not sit in a predictable position."""
    b = h.bank
    ctx = Ctx(h.hotel, h.clock.now())
    t = b.get("wakeup_time")
    stay = {"stay_id": "X", "room": "101", "adults": 1, "children": 0, "solo": True}
    logs = {"pos": [], "minibar": [], "hemy_checkin": [], "requests": [{"ts": ctx.now.isoformat(), "room": "101",
                                                                         "kind": "wake_up", "detail": "07:00"}]}
    pos = []
    rng = random.Random(1)
    for _ in range(400):
        built = b.build_options(t, stay, logs, rng, ctx)
        pos.append([o["value"] for o in built["options"]].index("07:00"))
    counts = [pos.count(i) for i in range(5)]
    assert min(counts) > 40, counts


def test_eligibility_rules(h, tmp_path):
    b = h.bank
    ctx = Ctx(h.hotel, h.clock.now())
    for s in h.hotel.in_house():
        logs = h.hotel.logs_for(s)
        ids = {c.template.id for c in b.eligible_candidates(s, logs, set(), [], ctx)}
        if not s.get("solo"):
            assert not ids & {"minibar_item", "minibar_drink", "minibar_snack", "minibar_any"}, s["stay_id"]
        if not any(r.get("outlet") == "bar" for r in logs["pos"]):
            assert not ids & {"bar_item", "bar_time", "bar_count"}
        if not logs["hemy_checkin"]:
            assert "hemy_topic" not in ids
        assert "room_tv" not in ids


def test_checked_out_guest_lines_do_not_count_for_the_next_guest(h):
    """Log lines of an earlier stay in the same room belong to that stay only."""
    out = [s for s in h.hotel.stays if s.get("status") == "checked_out"]
    assert out
    for s in out:
        nxt = h.hotel.in_house_by_room(s["room"])
        if not nxt:
            continue
        mine = {r["ts"] for k in ("pos", "minibar", "requests", "hemy_checkin") for r in h.hotel.logs_for(s)[k]}
        theirs = {r["ts"] for k in ("pos", "minibar", "requests", "hemy_checkin") for r in h.hotel.logs_for(nxt)[k]}
        assert not (mine & theirs)


def test_excludes_block_only_what_a_question_gives_away(h, monkeypatch):
    """Asking the bar order reveals that the guest charged at the bar, so charges_where must not follow it.
    The file declares it one way; since the night pass (HEMY_EXCLUDES=stay) the engine applies it both ways, since
    a bar question after charges_where would tell whether that answer was right (F13, F5). The evening's rule,
    one way within a session, is HEMY_EXCLUDES=session. The same for a request time and request_kind."""
    b = h.bank
    ctx = Ctx(h.hotel, h.clock.now())
    for tid, gives_away in (("bar_item", "charges_where"), ("wakeup_time", "request_kind"),
                            ("taxi_destination", "request_kind"), ("room_service_item", "charges_where")):
        assert gives_away in b.get(tid).excludes
        assert tid not in b.get(gives_away).excludes
    for a, c in (("minibar_item", "minibar_any"), ("checkin_time", "arrival_window")):   # same fact: both ways
        assert c in b.get(a).excludes and a in b.get(c).excludes
    stays = [s for s in h.hotel.in_house() if s.get("room")]
    s = next(s for s in stays if {"bar_item", "charges_where"} <= {c.template.id for c in b.eligible_candidates(
        s, h.hotel.logs_for(s), set(), [], ctx)})
    logs = h.hotel.logs_for(s)
    after_bar = {c.template.id for c in b.eligible_candidates(s, logs, {"bar_item"}, [], ctx, session_asked={"bar_item"})}
    after_ch = {c.template.id for c in b.eligible_candidates(s, logs, {"charges_where"}, [], ctx,
                                                            session_asked={"charges_where"})}
    assert "charges_where" not in after_bar and "bar_item" not in after_ch
    monkeypatch.setenv("HEMY_EXCLUDES", "session")
    after_bar = {c.template.id for c in b.eligible_candidates(s, logs, {"bar_item"}, [], ctx, session_asked={"bar_item"})}
    after_ch = {c.template.id for c in b.eligible_candidates(s, logs, {"charges_where"}, [], ctx,
                                                            session_asked={"charges_where"})}
    assert "charges_where" not in after_bar and "bar_item" in after_ch
