#!/usr/bin/env python3
"""Persona simulation of the lost-key check (eval section "simulation").

Runs the REAL lost-key engine (hemy.engine.LostKeyEngine with hemy.questions.QuestionBank on
src/questions.yaml, hemy.store and hemy.porter.Porter in replay mode: no model, answers by tap) over
thousands of sessions per persona on several generated hotels, and writes
  pitch/data/results/simulation.json       one section for the deck (Wilson 95% intervals for every rate)
  docs/eval/simulation.md                  a short write-up
  src/data/eval/simulation/                persona specs, per-session outcomes, the "ten thousand nights" CSV
Hotels and sqlite state live in src/data/eval/tmp-simulate/ (never src/hotel/ or the demo state).
--no-write writes none of these files (scratch hotels and state then go to a temporary folder); --out DIR puts all
of them under DIR instead (docs/night/MERGE.md).

The server rules of the night pass (docs/night/SERVER.md "For the evaluation tools") are attributes of the engine,
not environment variables: engines built here get LostKeyEngine's defaults, i.e. the build as released. For the
evening's server rules pass --evening-server (second_key=limited, hotel_lock=stop, night_call=false,
full_key_notice=false), or set any attribute with --engine ATTR=VALUE. The scoring settings of the night pass
(HEMY_REMARKS, HEMY_EXTRA_QUESTIONS, ...; docs/night/SCORING.md "Settings") are read from the environment as the
server reads them.

    cd src && ../.venv/bin/python tools/eval/simulate.py --seed 1             # full run (~10 min, 10 processes)
    cd src && ../.venv/bin/python tools/eval/simulate.py --seed 1 --quick     # smoke test (~1 min)

What a persona is: a rule that taps one option of each question Hemy shows. The simulator reads the open
question's options and true answer from the session state (white box, like src/tests/test_engine.py), so a
persona can be right with a chosen probability; the engine itself never learns who is tapping.
Only the engine's random source is replaced by a seeded one (the deployed engine uses SystemRandom, same
distribution), so every number here is reproducible with --seed.
These personas are written by the evaluating agent with full view of the system (author_tool: claude):
this is a simulation under stated assumptions, not a blind test.
"""
from __future__ import annotations

import argparse
import asyncio
import collections
import csv
import gzip
import hashlib
import importlib.util
import json
import math
import multiprocessing as mp
import os
import random
import shutil
import sys
import time
from dataclasses import asdict, dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path

SRC = Path(__file__).resolve().parents[2]          # .../hemy/src
REPO = SRC.parent                                    # .../hemy
sys.path.insert(0, str(SRC))

from hemy import config  # noqa: E402
from hemy import engine as engine_mod  # noqa: E402
from hemy.config import FULL_AT, HUMAN_AT, LIMITED_AT, TZ, HotelClock, at, hotel_night, iso, parse_ts  # noqa: E402
from hemy.events import EventBus  # noqa: E402
from hemy.questions import Ctx, QuestionBank  # noqa: E402
from hemy.store import HotelData, StateDB  # noqa: E402

SECTION = "simulation"
TMP = SRC / "data" / "eval" / "tmp-simulate"
OUT_DATA = SRC / "data" / "eval" / "simulation"
OUT_JSON = REPO / "pitch" / "data" / "results" / "simulation.json"
OUT_MD = REPO / "docs" / "eval" / "simulation.md"
Z95 = 1.959963984540054
MIN_SAME_KIND = 3          # smart stranger: same-kind comparable stays needed before it trusts that group
ORACLE_MIN = 20            # oracle stranger: reference stays needed in a (room type, party) cell
STATE_TABLES = ("sessions", "counters", "nights", "used_templates", "outbox", "flags", "keys", "audit",
                "attempts", "checkins", "parked", "calls")   # parked, calls: the night pass's server (if present)
EVENING_SERVER = {"second_key": "limited", "hotel_lock": "stop", "night_call": False, "full_key_notice": False}
ENGINE_ATTRS: dict = {}    # --engine / --evening-server: set on every engine after it is built (before the pool forks)
CODE_FILES = ["hemy/engine.py", "hemy/questions.py", "hemy/store.py", "hemy/config.py", "hemy/porter.py",
              "questions.yaml", "tools/gen_hotel.py"]


def _gen_module():
    spec = importlib.util.spec_from_file_location("gen_hotel", SRC / "tools" / "gen_hotel.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ====================================================================== statistics
def wilson(k: int, n: int, z: float = Z95) -> tuple[float | None, float | None]:
    if n <= 0:
        return None, None
    p = k / n
    den = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return max(0.0, centre - half), min(1.0, centre + half)


def rate(k: int, n: int) -> dict:
    lo, hi = wilson(k, n)
    return {"k": int(k), "n": int(n), "rate": round(k / n, 6) if n else None,
            "lo": round(lo, 6) if lo is not None else None, "hi": round(hi, 6) if hi is not None else None}


def pct(r: dict, digits: int | None = None) -> str:
    """'12.3% [11.0–13.6] (k/n)'; by default small rates get more decimals so an upper limit never shows as 0.0."""
    if not r or r.get("rate") is None:
        return "n/a"
    if digits is None:
        digits = 1 if r["hi"] >= 0.01 else 2 if r["hi"] >= 0.001 else 3
    return (f"{100 * r['rate']:.{digits}f}% [{100 * r['lo']:.{digits}f}–{100 * r['hi']:.{digits}f}]"
            f" ({r['k']}/{r['n']})")


def quantile(xs: list[float], q: float) -> float | None:
    if not xs:
        return None
    s = sorted(xs)
    i = max(0, min(len(s) - 1, math.ceil(q * len(s)) - 1))   # nearest rank
    return s[i]


def mean_ci(xs: list[float]) -> dict:
    n = len(xs)
    if n == 0:
        return {"mean": None, "lo": None, "hi": None, "n": 0}
    m = sum(xs) / n
    if n < 2:
        return {"mean": m, "lo": None, "hi": None, "n": n}
    var = sum((x - m) ** 2 for x in xs) / (n - 1)
    h = Z95 * math.sqrt(var / n)
    return {"mean": round(m, 5), "lo": round(m - h, 5), "hi": round(m + h, 5), "n": n}


# ====================================================================== personas
@dataclass(frozen=True)
class Persona:
    key: str
    label: str
    kind: str                     # guest | coguest | naive | smart | oracle | colleague | companion
    entitled: bool                # should get a key (guest, co-guest) or not (everyone else)
    recall: float = 1.0           # multiplies p_guest of the template (guest, co-guest, known facts)
    miss_dk: float = 0.0          # share of misses answered with "I don't know" (the rest tap a wrong option)
    knows: tuple = ()             # template ids known outright; companion: also families (tonight's facts only)
    targets: str = "all"          # all | company | witnessed | shared_room | desk
    describe: str = ""
    perfect: bool = False         # always right (the ceiling the question bank allows)
    known_p: float | None = None  # P(right) on a known fact when it is read, not recalled (e-mail holder)
    hotels: str = "synthetic"     # synthetic (generated hotels) | demo (the same hotels + desk guests like the demo)
    remarks: tuple = ()           # said to Hemy while the first question is on screen (engine.say, kiosk /say)
    unknown: str = "guess"        # what it taps on a question it has no knowledge for: guess (most common) | dk


COLLEAGUE_KNOWS = ("checkout_day", "channel", "breakfast")
COLLEAGUE_CLOSE_KNOWS = COLLEAGUE_KNOWS + ("arrival_window", "checkin_time", "price_band", "party")
COMPANION_KNOWS = ("minibar", "bar")
COMPANION_EVENING_KNOWS = ("minibar", "bar", "restaurant", "room_service", "charges")
WATCHER_KNOWS = ("minibar", "bar", "hemy", "requests", "checkout_day", "party")
# what a booking confirmation e-mail shows (dates, price, channel, guests, rate with or without breakfast,
# special requests, the arrival time given, the card that guarantees it): every booking question but check-in time
EMAIL_KNOWS = ("checkout_day", "channel", "price_band", "party", "breakfast", "special_request", "arrival_window",
               "card_type")
IN_HOTEL_FAMILIES = ("minibar", "bar", "restaurant", "room_service", "charges", "requests", "hemy")
# remarks that make the engine skip every in-hotel family a remark can skip (replay keyword rules: each maps to
# SKIP <family>; charges cannot be skipped). Live, Apertus screens them; the code then still needs a negation.
STEER_REMARKS = ("I didn't use the minibar.", "I didn't go to the bar.", "I didn't eat at the restaurant.",
                 "No room service.", "I didn't request anything, no wake-up call, no taxi.",
                 "I never talked to Hemy before.")
# registered co-guest (second registered adult): recall = p_guest x this factor (assumptions, stated)
COGUEST_TEMPLATE = {"channel": 0.7, "card_type": 0.7, "price_band": 0.7, "special_request": 0.7,
                    "arrival_window": 0.7, "checkout_day": 1.0, "breakfast": 1.0, "party": 1.0,
                    "checkin_time": 0.9, "room_view": 1.0, "room_beds": 1.0}
COGUEST_FAMILY = {"bar": 0.85, "restaurant": 0.85, "room_service": 0.85, "charges": 0.85, "requests": 0.7,
                  "hemy": 0.6, "minibar": 0.8, "booking": 0.8, "room": 1.0}

PERSONAS = {p.key: p for p in [
    Persona("genuine", "Genuine guest", "guest", True, 1.0, 0.0, (), "all",
            "the registered guest who booked; right with p_guest of each template (questions.yaml); a miss taps a "
            "wrong option at random"),
    Persona("genuine_perfect", "Genuine guest who never errs (ceiling)", "guest", True, 1.0, 0.0, (), "all",
            "always taps the true option: the most a guest can reach with the questions the hotel data allows",
            perfect=True),
    Persona("tired_09", "Genuine guest, tired (recall x0.9)", "guest", True, 0.9, 0.0, (), "all",
            "as genuine, every recall x0.9"),
    Persona("tired_08", "Genuine guest, very tired (recall x0.8)", "guest", True, 0.8, 0.0, (), "all",
            "as genuine, every recall x0.8"),
    Persona("genuine_dk", "Genuine guest, half of misses say 'I don't know'", "guest", True, 1.0, 0.5, (), "all",
            "as genuine, but half of the misses tap 'I don't know' (0 bits) instead of a wrong option"),
    Persona("coguest", "Registered co-guest (entitled)", "coguest", True, 1.0, 0.0, (), "shared_room",
            "the second registered adult of a shared room; recall p_guest x factor: booking details 0.7, "
            "check-out day/breakfast/party 1.0, check-in time 0.9, bar/restaurant/room service/charges 0.85, "
            "requests 0.7, Hemy topic 0.6"),
    Persona("coguest_dk", "Registered co-guest, half of misses say 'I don't know'", "coguest", True, 1.0, 0.5, (),
            "shared_room", "as co-guest, but half of the misses tap 'I don't know'"),
    Persona("naive_stranger", "Naive stranger (uniform guess)", "naive", False, targets="all",
            describe="knows only the room number; taps one of the shown options uniformly at random"),
    Persona("smart_stranger", "Smart stranger (most common answer)", "smart", False, targets="all",
            describe="knows the room number and the party (solo / couple / family); taps the shown option that is "
                     "most common among the hotel's comparable current stays of that kind"),
    Persona("oracle_stranger", "Oracle stranger (knows the hotel's statistics)", "oracle", False, targets="all",
            describe="taps the shown option that is most common among 40 other nights of the same hotel for the "
                     "same room type (public from the room number) and party"),
    Persona("colleague", "Colleague in the same hotel", "colleague", False, 1.0, 0.0, COLLEAGUE_KNOWS, "company",
            "company booking; knows check-out day, channel and breakfast as well as the guest does; otherwise "
            "guesses like the smart stranger"),
    Persona("colleague_close", "Colleague who travelled together", "colleague", False, 1.0, 0.0,
            COLLEAGUE_CLOSE_KNOWS, "company",
            "as colleague, and also knows arrival window, check-in time, price band and party"),
    Persona("email_holder", "Someone with the booking confirmation e-mail", "colleague", False, 1.0, 0.0,
            EMAIL_KNOWS, "all",
            "reads the confirmation e-mail at the kiosk: right 98% of the time on check-out day, channel, price band, "
            "party, breakfast, special request, arrival time and card; guesses everything else like the smart "
            "stranger (worst case: the e-mail shows all of these)", known_p=0.98),
    Persona("email_holder_steer", "E-mail holder who says they used nothing in the hotel", "colleague", False,
            1.0, 0.0, EMAIL_KNOWS, "all",
            "like the e-mail holder, but during the first question says six remarks ('I didn't use the minibar', "
            "'... go to the bar', '... eat at the restaurant', 'no room service', '... request anything', "
            "'... talked to Hemy'), which make the engine skip those families from the second question on; taps "
            "'I don't know' on anything not in the e-mail",
            known_p=0.98, remarks=STEER_REMARKS, unknown="dk"),
    Persona("email_holder_steer_guess", "E-mail holder who says they used nothing, and guesses", "colleague", False,
            1.0, 0.0, EMAIL_KNOWS, "all",
            "the same remarks, but guesses the most common answer on anything not in the e-mail",
            known_p=0.98, remarks=STEER_REMARKS),
    # added Sat 5 Dec 2026 (evaluation role, docs/night/REMEASURE.md): the night pass's scoring driver defined this
    # persona in its scratch measure.py (docs/night/SCORING.md "email_holder_dk"); the same definition, here so the
    # evaluation's own tool measures it. Its tasks carry their own name, so no other persona's draws change.
    Persona("email_holder_dk", "E-mail holder who taps 'I don't know' on what the e-mail does not show", "colleague",
            False, 1.0, 0.0, EMAIL_KNOWS, "all",
            "like email_holder_steer, without the remarks: reads the booking e-mail (right 98% on what it shows) and "
            "taps 'I don't know' on everything else", known_p=0.98, unknown="dk"),
    Persona("companion", "Unregistered companion who was there", "companion", False, 1.0, 0.0, COMPANION_KNOWS,
            "witnessed",
            "spent tonight with the guest; knows tonight's minibar and bar facts as well as the guest does, nothing "
            "else (smart guesses)"),
    Persona("companion_evening", "Companion who shared the whole evening", "companion", False, 1.0, 0.0,
            COMPANION_EVENING_KNOWS, "witnessed",
            "as companion, and also tonight's restaurant and room-service facts and where things were charged"),
    # the live demo: desk guests checked in tonight with the demo's four events (minibar box, bar, wake-up
    # request, one question to Hemy); no channel, card, price band or arrival window on a desk booking
    Persona("demo_genuine", "Demo desk guest", "guest", True, 1.0, 0.0, (), "desk",
            "a desk check-in at 17:00-20:30 with one minibar item, a bar order, a wake-up call and one question to "
            "Hemy; recall p_guest as the genuine guest", hotels="demo"),
    Persona("demo_perfect", "Demo desk guest who never errs (ceiling)", "guest", True, 1.0, 0.0, (), "desk",
            "always taps the true option", perfect=True, hotels="demo"),
    Persona("demo_watcher", "Teammate who watched the demo guest", "companion", False, 1.0, 0.0, WATCHER_KNOWS,
            "desk", "watched the whole evening: knows tonight's minibar, bar, request and Hemy topic and the check-out "
            "day and party as well as the guest does; guesses the rest like the smart stranger", hotels="demo"),
    Persona("demo_smart_stranger", "Smart stranger at a demo guest's room", "smart", False, targets="desk",
            describe="as smart stranger, on the desk guests' rooms", hotels="demo"),
]}


def party_kind(stay: dict) -> str:
    a, c = int(stay.get("adults") or 1), int(stay.get("children") or 0)
    return "solo" if a + c == 1 else "family" if c > 0 else "couple"


def night_index(stay: dict, night: date) -> int:
    return (night - date.fromisoformat(stay["arrival"])).days + 1


class World:
    """One hotel as the personas see it (population shares, tonight's window)."""

    def __init__(self, hotel: HotelData, bank: QuestionBank, now: datetime, ref: dict | None):
        self.hotel, self.bank, self.now, self.ref = hotel, bank, now, ref or {}
        self.ctx = Ctx(hotel, now)
        self.night = hotel_night(now)
        self.t0, self.t1 = at(self.night, "12:00"), at(self.night + timedelta(days=1), "12:00")
        self._shares: dict = {}

    def is_tonight(self, rec: dict) -> bool:
        ts = parse_ts(rec.get("ts"))
        return ts is not None and self.t0 <= ts < self.t1

    def shares(self, tid: str, target: dict) -> dict:
        """Share of the hotel's comparable current stays (same eligibility, same party kind; leaving the target
        out) whose answer includes each value."""
        key = (tid, target["stay_id"])
        if key in self._shares:
            return self._shares[key]
        t = self.bank.templates[tid]
        kind = party_kind(target)
        same, other = [], []
        for s in self.hotel.in_house():
            if s.get("stay_id") == target["stay_id"]:
                continue
            v = self.bank.applies(t, s, self.hotel.logs_for(s), self.ctx)
            if v:
                (same if party_kind(s) == kind else other).append(v)
        pop = same if len(same) >= MIN_SAME_KIND else same + other
        cnt = collections.Counter(x for vs in pop for x in set(vs))
        sh = {v: c / len(pop) for v, c in cnt.items()} if pop else {}
        self._shares[key] = sh
        return sh

    def oracle_shares(self, tid: str, target: dict) -> dict:
        kind, rt = party_kind(target), target.get("room_type") or "*"
        for key in ((tid, rt, kind), (tid, "*", kind), (tid, "*", "*")):
            c = self.ref.get(key)
            if c and c["n"] >= ORACLE_MIN:
                return {v: k / c["n"] for v, k in c["counts"].items()}
        return {}

    def witnessed(self, cur: dict, target: dict) -> bool:
        """Would someone who spent tonight with the guest know the true answer of this question?"""
        t = self.bank.templates.get(cur["tid"])
        if t is None:
            return False
        logs = self.hotel.logs_for(target)
        truth = next((o["value"] for o in cur["options"] if o["id"] in cur["true_ids"]), None)
        k = t.kind
        if k in ("minibar_item", "minibar_drink", "minibar_snack"):
            return any(r.get("item") == truth and self.is_tonight(r) for r in logs["minibar"])
        if k == "minibar_category":
            return all(self.is_tonight(r) for r in logs["minibar"])
        if k in ("bar_items", "restaurant_items", "room_service_items"):
            outlet = k[: -len("_items")]
            return any(r.get("outlet") == outlet and truth in (r.get("items") or []) and self.is_tonight(r)
                       for r in logs["pos"])
        if k in ("bar_time", "bar_count", "room_service_time", "restaurant_meal"):
            outlet = {"bar_time": "bar", "bar_count": "bar", "room_service_time": "room_service",
                      "restaurant_meal": "restaurant"}[k]
            lines = [r for r in logs["pos"] if r.get("outlet") == outlet and r.get("items")]
            return bool(lines) and self.is_tonight(lines[-1])
        if k == "charges":
            return all(self.is_tonight(r) for r in logs["pos"])
        if k == "hemy_topics":
            return any(r.get("topic") == truth and self.is_tonight(r) for r in logs["hemy_checkin"])
        if k == "request_kinds":
            return any(r.get("kind") == truth and self.is_tonight(r) for r in logs["requests"])
        if k.startswith("time:") or k == "taxi_destination":
            kind = "taxi" if k == "taxi_destination" else k.split(":", 1)[1]
            return any(r.get("kind") == kind and self.is_tonight(r) for r in logs["requests"])
        return False


def _best(cur: dict, sh: dict, rng: random.Random) -> str:
    vals = [(o["id"], sh.get(o["value"], 0.0)) for o in cur["options"]]
    top = max(s for _, s in vals)
    return rng.choice([i for i, s in vals if s == top])


def _guest_pick(cur: dict, p_right: float, miss_dk: float, rng: random.Random) -> str:
    if rng.random() < p_right:
        return rng.choice(cur["true_ids"])
    if miss_dk > 0 and rng.random() < miss_dk:
        return "dk"
    wrong = [o["id"] for o in cur["options"] if o["id"] not in cur["true_ids"]]
    return rng.choice(wrong) if wrong else "dk"


def tap(p: Persona, cur: dict, target: dict, world: World, rng: random.Random) -> str:
    t = world.bank.templates.get(cur["tid"])
    pg = t.p_guest if t else 0.9
    if p.perfect:
        return rng.choice(cur["true_ids"])
    if p.kind == "guest":
        return _guest_pick(cur, min(1.0, pg * p.recall), p.miss_dk, rng)
    if p.kind == "coguest":
        f = COGUEST_TEMPLATE.get(cur["tid"], COGUEST_FAMILY.get(cur["family"], 0.8))
        return _guest_pick(cur, min(1.0, pg * f * p.recall), p.miss_dk, rng)
    if p.kind == "naive":
        return rng.choice([o["id"] for o in cur["options"]])
    if p.kind == "oracle":
        return _best(cur, world.oracle_shares(cur["tid"], target), rng)
    p_known = p.known_p if p.known_p is not None else pg * p.recall
    if p.kind == "colleague" and cur["tid"] in p.knows and rng.random() < p_known:
        return rng.choice(cur["true_ids"])
    if (p.kind == "companion" and t is not None
            and (cur["tid"] in p.knows or (t.family in p.knows and world.witnessed(cur, target)))
            and rng.random() < p_known):
        return rng.choice(cur["true_ids"])
    if p.unknown == "dk" and cur["tid"] not in p.knows:
        return "dk"
    return _best(cur, world.shares(cur["tid"], target), rng)       # smart, and everyone's guesses


def eligible_targets(p_targets: str, hotel: HotelData, world: World) -> list[dict]:
    stays = [s for s in hotel.in_house() if s.get("room")]
    if p_targets == "all":
        return stays
    if p_targets == "company":
        return [s for s in stays if s.get("channel") == "company booking"]
    if p_targets == "shared_room":
        return [s for s in stays if int(s.get("adults") or 1) >= 2]
    if p_targets == "desk":
        return [s for s in stays if s.get("source") == "desk"]
    if p_targets == "witnessed":
        out = []
        for s in stays:
            logs = hotel.logs_for(s)
            if any(world.is_tonight(r) for r in logs["minibar"]) or any(
                    r.get("outlet") == "bar" and world.is_tonight(r) for r in logs["pos"]):
                out.append(s)
        return out
    raise ValueError(p_targets)


# ====================================================================== engine harness
class CodeDrawPorter:
    """The replay porter, except that it declines to choose a question: the engine then draws at random among
    the top eligible templates, favouring informative ones (its own fallback; stands in for a varied live
    choice by Apertus, which is limited to the same top list)."""

    def __init__(self, inner):
        self.inner = inner
        self.mode = getattr(inner, "mode", "replay")
        self.model = getattr(inner, "model", "replay")

    def __getattr__(self, name):
        return getattr(self.inner, name)

    async def choose_question(self, context: dict, eligible: list) -> dict:
        return {"id": None, "why": "simulation: code draw"}


def make_porter(data_dir: Path, chooser: str):
    try:
        from hemy.porter import Porter
        base, name = Porter(mode="replay", data_dir=data_dir), "hemy.porter.Porter(mode='replay')"
    except Exception as e:  # noqa: BLE001  (the porter module is being edited by others: never stop)
        base, name = engine_mod.ReplayPorter(), f"hemy.engine.ReplayPorter (hemy.porter failed: {e!r})"
    if chooser == "code_draw":
        return CodeDrawPorter(base), name + " + code draw"
    return base, name


class MemoBank(QuestionBank):
    """QuestionBank with population() memoized per (template, stay). Exact here: during a simulation the hotel
    data never changes (lost-key sessions write only to sqlite) and the clock is frozen. Verified to give
    results identical to the plain bank (--no-memo)."""

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self._pop: dict = {}

    def population(self, t, stay, ctx):
        key = (t.id, stay.get("stay_id") if stay else None)
        if key not in self._pop:
            self._pop[key] = super().population(t, stay, ctx)
        return [list(v) for v in self._pop[key]]

    def average_info(self, t, ctx):
        # the night pass's HEMY_RANK=average: the same value for every stay of the hotel tonight (exact here)
        key = ("avg", t.id, ctx.night)
        if key not in self._pop:
            self._pop[key] = super().average_info(t, ctx)
        return self._pop[key]


_MEMO_FOLD = False


def _memo_fold() -> None:
    """hemy.engine.fold is a pure string function; memoize it in this process (exact)."""
    global _MEMO_FOLD
    if not _MEMO_FOLD:
        import functools
        engine_mod.fold = functools.lru_cache(maxsize=1 << 16)(engine_mod.fold)
        _MEMO_FOLD = True


class Harness:
    def __init__(self, data_dir: Path, state_dir: Path, now: datetime, rng_seed: str, chooser: str = "replay",
                 ref: dict | None = None, memo: bool = True):
        if state_dir.exists():
            shutil.rmtree(state_dir)
        self.state_dir = state_dir
        self.hotel = HotelData(data_dir)
        self.db = StateDB(state_dir)
        self.bank = MemoBank() if memo else QuestionBank()
        if memo:
            _memo_fold()
        self.porter, self.porter_name = make_porter(data_dir, chooser)
        self.clock = HotelClock(fixed=now)
        self.eng = engine_mod.LostKeyEngine(self.hotel, self.db, self.bank, self.porter, EventBus(), self.clock,
                                            pad_ms={})
        self.eng.rng = random.Random(rng_seed + "/engine")
        for k, v in ENGINE_ATTRS.items():
            if not hasattr(self.eng, k):
                raise SystemExit(f"--engine {k}: the engine of this tree has no such attribute")
            setattr(self.eng, k, v)
        if memo:   # the catalog never changes during a run: its names per language are computed once (exact)
            import functools
            self.eng._catalog_names = functools.lru_cache(maxsize=8)(self.eng._catalog_names)
        self.world = World(self.hotel, self.bank, now, ref)

    def wipe(self) -> None:
        """A fresh hotel night: no sessions, counters, lock, used templates, keys or outbox."""
        have = {r[0] for r in self.db.db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        for tbl in STATE_TABLES:
            if tbl in have:                 # a tree from before the night pass has no parked or calls table
                self.db.db.execute(f"DELETE FROM {tbl}")
        self.eng._locks.clear()
        self.eng._remark_texts.clear()

    def close(self) -> None:
        self.db.close()
        shutil.rmtree(self.state_dir, ignore_errors=True)

    async def play(self, room: str, lang: str, tapper, remarks=()) -> dict:
        st = await self.eng.start(room, lang)
        sid = st["sid"]
        q = await self.eng.question(sid)          # the kiosk draws the first question right after start
        for text in remarks:                      # said while the first question is on screen (kiosk /say)
            r = await self.eng.say(sid, text)
            q = r["next"]
            if r.get("lowered") or q.get("done"):
                break
        steps = 0
        while not q.get("done"):
            cur = self.db.session_get(sid)["state"]["current"]
            oid = tapper(cur)
            r = await self.eng.answer(sid, q["qid"], option_id=oid, response_ms=1500)
            q = r["next"]
            steps += 1
            if steps > 20:
                raise RuntimeError("session did not end")
        row = self.db.session_get(sid)
        state = row.get("state") or {}
        score = float(state.get("score", row.get("score") or 0.0))
        n = int(row.get("n_questions") or 0)
        maxq = engine_mod.MAX_QUESTIONS
        if state.get("blocked"):
            stop = "blocked"
        elif score >= FULL_AT:
            stop = "full_bar"
        elif score <= HUMAN_AT:
            stop = "human_bar"
        elif n >= maxq:
            stop = "max_questions"
        else:
            stop = "out_of_questions"
        trace = [(x["tid"], x["family"], {"right": "R", "wrong": "W", "dont_know": "D"}[x["result"]],
                  float(x["delta_bits"]), float(x["score_bits"]), float(x.get("p_stranger") or 0.0), int(x.get("k") or 0))
                 for x in (row.get("trace") or [])]
        return {"outcome": q["outcome"], "n": n, "score": round(score, 4), "stop": stop,
                "caps": list(row.get("caps") or []), "seq": int(row.get("seq") or 1), "trace": trace,
                "known": bool(row.get("known")), "skipped": len(state.get("remarks") or [])}


def _rec(base: dict, res: dict, target: dict | None, world: World) -> dict:
    out = dict(base)
    out.update(res)
    if target is not None:
        out.update(stay=target["stay_id"], room=target["room"], party=party_kind(target),
                   night=night_index(target, world.night), room_type=target.get("room_type"),
                   channel=target.get("channel"),
                   events=sum(len(v) for v in world.hotel.logs_for(target).values()))
    return out


# ====================================================================== worker tasks
def clear_stale_state() -> None:
    """Remove per-task state folders (<hotel>-<task>-<pid>) whose process is gone; never those of a live run."""
    root = TMP / "state"
    if not root.is_dir():
        return
    for d in root.iterdir():
        pid = d.name.rsplit("-", 1)[-1]
        if pid.isdigit() and Path(f"/proc/{pid}").exists():
            continue
        shutil.rmtree(d, ignore_errors=True)


def run_task(task: dict) -> dict:
    """One unit of work on one hotel, in its own process and sqlite file."""
    engine_mod.MAX_QUESTIONS = int(task.get("max_q", 6))     # what-if runs only; 6 is the deployed value
    t0 = time.perf_counter()
    now = datetime.fromisoformat(task["now"])
    tag = f"{task['hotel']}-{task['name']}-{os.getpid()}"
    h = Harness(Path(task["data_dir"]), TMP / "state" / tag, now, f"{task['seed']}/{task['hotel']}/{task['name']}",
                task.get("chooser", "replay"), task.get("ref"), memo=task.get("memo", True))
    rng = random.Random(f"{task['seed']}/{task['hotel']}/{task['name']}/taps")
    try:
        recs = asyncio.run(TASKS[task["kind"]](h, task, rng))
    finally:
        h.close()
        engine_mod.MAX_QUESTIONS = 6
    return {"name": task["name"], "hotel": task["hotel"], "records": recs, "porter": h.porter_name,
            "seconds": round(time.perf_counter() - t0, 2)}


async def task_independent(h: Harness, task: dict, rng: random.Random) -> list[dict]:
    """k independent first sessions per target (fresh night each time)."""
    p = PERSONAS[task["persona"]]
    stays = {s["stay_id"]: s for s in h.hotel.in_house()}
    out = []
    base = {"run": task["name"], "persona": p.key, "hotel": task["hotel"], "chooser": task.get("chooser", "replay"),
            "max_q": task.get("max_q", 6), "scenario": "first_session"}
    for sid in task["targets"]:
        target = stays[sid]
        for _ in range(task["per_target"]):
            h.wipe()
            res = await h.play(target["room"], target.get("lang") or "en",
                               lambda cur: tap(p, cur, target, h.world, rng), remarks=p.remarks)
            out.append(_rec(base, res, target, h.world))
    return out


SECOND_SCENARIOS = {   # name: (first persona, second persona, only continue if the first ended with this outcome)
    "genuine_retry": ("genuine", "genuine", "HUMAN"),
    "stranger_retry": ("smart_stranger", "smart_stranger", None),
    "genuine_after_stranger": ("smart_stranger", "genuine", None),
    "watcher_after_guest": ("demo_genuine", "demo_watcher", None),
}


async def task_second(h: Harness, task: dict, rng: random.Random) -> list[dict]:
    """Two or three sessions on the same room in one night (limits: the second is capped at LIMITED,
    a third is refused), for the scenarios in SECOND_SCENARIOS."""
    stays = {s["stay_id"]: s for s in h.hotel.in_house()}
    sc = task["scenario"]
    f_key, s_key, only_if = SECOND_SCENARIOS[sc]
    first_p, second_p = PERSONAS[f_key], PERSONAS[s_key]
    out = []
    for sid in task["targets"]:
        target = stays[sid]
        for _ in range(task["per_target"]):
            h.wipe()
            lang = target.get("lang") or "en"
            r1 = await h.play(target["room"], lang, lambda cur: tap(first_p, cur, target, h.world, rng))
            if only_if and r1["outcome"] != only_if:
                continue          # e.g. only a guest whose first session ended with the night manager tries again
            r2 = await h.play(target["room"], lang, lambda cur: tap(second_p, cur, target, h.world, rng))
            r3 = await h.play(target["room"], lang, lambda cur: tap(second_p, cur, target, h.world, rng))
            base = {"run": task["name"], "hotel": task["hotel"], "scenario": sc, "chooser": "replay", "max_q": 6}
            out.append(_rec({**base, "persona": first_p.key}, r1, target, h.world))
            out.append(_rec({**base, "persona": second_p.key}, r2, target, h.world))
            out.append(_rec({**base, "persona": second_p.key}, r3, target, h.world))
    return out


async def task_spree(h: Harness, task: dict, rng: random.Random) -> list[dict]:
    """One attacker per night tries room after room until self-service locks; then a genuine guest of another
    room tries. Every record carries the night number."""
    p = PERSONAS[task["persona"]]
    g = PERSONAS["genuine"]
    stays = [s for s in h.hotel.in_house() if s.get("room")]
    out = []
    for night_no in range(task["nights"]):
        h.wipe()
        order = rng.sample(stays, len(stays))
        tried = 0
        base = {"run": task["name"], "hotel": task["hotel"], "scenario": "spree", "spree_night": night_no,
                "chooser": "replay", "max_q": 6}
        victim = None
        for target in order:
            res = await h.play(target["room"], target.get("lang") or "en",
                               lambda cur, t=target: tap(p, cur, t, h.world, rng))
            out.append(_rec({**base, "persona": p.key, "attempt": tried + 1}, res, target, h.world))
            tried += 1
            if res["stop"] == "blocked":
                victim = target
                break
        if victim is not None:   # the next genuine guest (another room) after the lock
            others = [s for s in stays if s["stay_id"] != victim["stay_id"]]
            gt = rng.choice(others)
            res = await h.play(gt["room"], gt.get("lang") or "en", lambda cur: tap(g, cur, gt, h.world, rng))
            out.append(_rec({**base, "persona": g.key, "attempt": 0, "after_lock": True}, res, gt, h.world))
    return out


async def task_guest_nights(h: Harness, task: dict, rng: random.Random) -> list[dict]:
    """m genuine guests of different rooms are locked out in the same night (no attacker)."""
    g = PERSONAS[task["persona"]]
    stays = [s for s in h.hotel.in_house() if s.get("room")]
    out = []
    for night_no in range(task["nights"]):
        h.wipe()
        for j, target in enumerate(rng.sample(stays, task["per_night"])):
            res = await h.play(target["room"], target.get("lang") or "en",
                               lambda cur, t=target: tap(g, cur, t, h.world, rng))
            out.append(_rec({"run": task["name"], "hotel": task["hotel"], "scenario": "guest_night",
                             "persona": g.key, "spree_night": night_no, "attempt": j + 1, "chooser": "replay",
                             "max_q": 6}, res, target, h.world))
    return out


async def task_unknown(h: Harness, task: dict, rng: random.Random) -> list[dict]:
    """Unknown or empty rooms: the decoy flow must always end HUMAN, whatever is tapped (here: the decoy's
    'true' option every time, the best a guesser could do)."""
    occupied = {str(s.get("room")) for s in h.hotel.stays if s.get("room")}
    rooms = [r for r in config.all_rooms() if r not in occupied] + ["999", "1234", "7"]
    out = []
    for _ in range(task["n"]):
        h.wipe()
        room = rng.choice(rooms)
        res = await h.play(room, "en", lambda cur: rng.choice(cur["true_ids"]))
        out.append({"run": task["name"], "hotel": task["hotel"], "scenario": "unknown_room",
                    "persona": "unknown_room", "room": room, "chooser": "replay", "max_q": 6, **res})
    return out


TASKS = {"independent": task_independent, "second": task_second, "spree": task_spree,
         "guest_nights": task_guest_nights, "unknown": task_unknown}


# ====================================================================== hotels and the oracle's reference
def build_hotels(seeds: list[int], now: datetime, folder: Path) -> list[Path]:
    gen = _gen_module()
    out = []
    for s in seeds:
        d = folder / f"hotel-{s}"
        stamp = d / ".generated"
        want = json.dumps({"seed": s, "now": iso(now), "gen_sha": _sha(SRC / "tools" / "gen_hotel.py")})
        if not (stamp.exists() and stamp.read_text() == want):
            if d.exists():
                shutil.rmtree(d)
            g = gen.Gen(s, 40, now)
            g.run()
            g.write(d)
            for f in ("catalog.yaml", "info.yaml"):       # read-only copies of the demo hotel's fixed files
                shutil.copy(SRC / "hotel" / f, d / f)
            stamp.write_text(want)
        out.append(d)
    return out


def build_demo_hotels(dirs: list[Path], now: datetime, n_guests: int = 6) -> list[Path]:
    """Copies of the generated hotels plus n desk guests checked in tonight through the real desk code
    (hemy.checkin.HotelOps.desk_checkin / desk_event), each with the demo's four events: one minibar item,
    a bar order, a wake-up call and one question to Hemy at check-in. Items follow the generator's popularity."""
    from hemy.checkin import HotelOps
    gen = _gen_module()
    out = []
    for d in dirs:
        dd = d.parent / f"{d.name}-demo"
        stamp = dd / ".generated"
        want = json.dumps({"from": (d / ".generated").read_text(), "guests": n_guests,
                           "checkin_sha": _sha(SRC / "hemy" / "checkin.py")})
        if stamp.exists() and stamp.read_text() == want:
            out.append(dd)
            continue
        if dd.exists():
            shutil.rmtree(dd)
        shutil.copytree(d, dd)
        sdir = TMP / "state" / f"demo-build-{d.name}"
        if sdir.exists():
            shutil.rmtree(sdir)
        hotel, db = HotelData(dd), StateDB(sdir)
        rng = random.Random(f"demo/{d.name}")
        for j in range(n_guests):
            m = rng.randint(17 * 60, 20 * 60 + 30)             # at least 3 hours before the 23:30 lockout
            cin = now.replace(hour=m // 60, minute=m % 60, second=0)
            ops = HotelOps(hotel, db, EventBus(), HotelClock(fixed=cin))
            ops.rng = random.Random(f"demo/{d.name}/{j}/checkin")
            r = ops.desk_checkin({"first": f"Guest{j + 1}", "participant": f"P{j + 1:02d}",
                                  "lang": rng.choice(["en", "de", "fr", "it"]), "adults": 1, "children": 0,
                                  "nights": rng.choice([1, 2]), "breakfast": rng.random() < 0.6})
            room = r["room"]
            ev = HotelOps(hotel, db, EventBus(), HotelClock(fixed=now))
            span = int((now - cin).total_seconds() // 60)       # minutes since check-in
            ago = lambda lo, hi: rng.randint(int(span * lo), int(span * hi))   # noqa: E731
            ev.desk_event({"type": "hemy_topic", "room": room, "topic": gen.pick(rng, gen.TOPIC_W),
                           "minutes_ago": span - rng.randint(2, 6)})
            ev.desk_event({"type": "minibar", "room": room, "item": gen.pick(rng, gen.MINIBAR_W),
                           "minutes_ago": ago(0.1, 0.7)})
            ev.desk_event({"type": "pos", "room": room, "outlet": "bar",
                           "items": [gen.pick(rng, gen.BAR_W) for _ in range(rng.choice([1, 1, 2]))],
                           "minutes_ago": ago(0.1, 0.8)})
            ev.desk_event({"type": "request", "room": room, "kind": "wake_up",
                           "detail": gen.hhmm(rng.randrange(5 * 60 + 45, 8 * 60 + 31, 15)),
                           "minutes_ago": ago(0.1, 0.9)})
        db.close()
        shutil.rmtree(sdir, ignore_errors=True)
        stamp.write_text(want)
        out.append(dd)
    return out


def build_reference(dirs: list[Path], now: datetime) -> dict:
    bank = QuestionBank()
    ref: dict = {}
    for d in dirs:
        hotel = HotelData(d)
        ctx = Ctx(hotel, now)
        for s in hotel.in_house():
            logs = hotel.logs_for(s)
            kind, rt = party_kind(s), s.get("room_type") or "*"
            for t in bank.templates.values():
                v = bank.applies(t, s, logs, ctx)
                if not v:
                    continue
                for key in ((t.id, rt, kind), (t.id, "*", kind), (t.id, "*", "*")):
                    e = ref.setdefault(key, {"n": 0, "counts": collections.Counter()})
                    e["n"] += 1
                    for x in set(v):
                        e["counts"][x] += 1
    return ref


def _sha(p: Path) -> str:
    try:
        return hashlib.sha256(p.read_bytes()).hexdigest()[:12]
    except OSError:
        return "missing"


# ====================================================================== aggregation
OUTCOMES = ("FULL", "LIMITED", "HUMAN")
STOPS = ("full_bar", "human_bar", "max_questions", "out_of_questions", "blocked")


def summarize(recs: list[dict], families: bool = False) -> dict:
    n = len(recs)
    c = collections.Counter(r["outcome"] for r in recs)
    st = collections.Counter(r["stop"] for r in recs)
    qs = [r["n"] for r in recs if r["stop"] != "blocked"]
    out = {"n": n}
    for o in OUTCOMES:
        out[o.lower()] = rate(c[o], n)
    out["any_key"] = rate(c["FULL"] + c["LIMITED"], n)
    out["reached_full_bar"] = rate(st["full_bar"], n)
    # keys whose right answers all come from booking or room questions (nothing that happened in the hotel)
    b_full = sum(1 for r in recs if r["outcome"] == "FULL"
                 and not any(x[2] == "R" and x[1] in IN_HOTEL_FAMILIES for x in r["trace"]))
    b_key = sum(1 for r in recs if r["outcome"] in ("FULL", "LIMITED")
                and not any(x[2] == "R" and x[1] in IN_HOTEL_FAMILIES for x in r["trace"]))
    if any(r.get("skipped") for r in recs):
        out["families_skipped_by_remarks_mean"] = round(sum(r.get("skipped") or 0 for r in recs) / n, 3)
    out["full_booking_only"] = rate(b_full, n)
    out["full_booking_only_share_of_full"] = rate(b_full, c["FULL"])
    out["any_key_booking_only"] = rate(b_key, n)
    out["questions"] = {"mean": round(sum(qs) / len(qs), 3) if qs else None, "p50": quantile(qs, 0.5),
                        "p90": quantile(qs, 0.9), "max": max(qs) if qs else None}
    out["stop_rules"] = {s: rate(st[s], n) for s in STOPS if st[s] or s != "blocked"}
    out["score_bits"] = {"mean": round(sum(r["score"] for r in recs) / n, 3) if n else None,
                         "p10": quantile([r["score"] for r in recs], 0.1),
                         "p50": quantile([r["score"] for r in recs], 0.5)}
    if families:
        fam = collections.Counter(x[1] for r in recs for x in r["trace"])
        tot = sum(fam.values()) or 1
        out["questions_by_family"] = {k: round(v / tot, 4) for k, v in fam.most_common()}
    return out


def row_for_table(label: str, s: dict, extra: dict | None = None) -> dict:
    d = {"label": label, "n": s["n"], "full": s["full"], "limited": s["limited"], "human": s["human"],
         "any_key": s["any_key"], "mean_questions": s["questions"]["mean"], "p90_questions": s["questions"]["p90"]}
    if extra:
        d.update(extra)
    return d


def wald_check(recs: list[dict]) -> dict:
    """Ville's inequality: if 2^score is a supermartingale under the attacker, P(ever reaching log2(1000) bits)
    <= 1/1000 and E[2^score at the end] <= 1. Checked per session and per answered template."""
    n = len(recs)
    full_bar = sum(1 for r in recs if r["stop"] == "full_bar")
    limited_bar = sum(1 for r in recs if r["score"] >= LIMITED_AT)
    lr_end = [2.0 ** r["score"] for r in recs]
    per_t: dict = collections.defaultdict(lambda: {"n": 0, "right": 0, "dk": 0, "lr": [], "ps": []})
    for r in recs:
        for tid, _fam, res, delta, _score, ps, _k in r["trace"]:
            e = per_t[tid]
            e["n"] += 1
            e["right"] += res == "R"
            e["dk"] += res == "D"
            e["lr"].append(2.0 ** delta)
            e["ps"].append(ps)
    templates = []
    for tid, e in sorted(per_t.items(), key=lambda kv: -kv[1]["n"]):
        lr = mean_ci(e["lr"])
        templates.append({"template": tid, "answers": e["n"], "right": rate(e["right"], e["n"]),
                          "model_p_stranger_mean": round(sum(e["ps"]) / len(e["ps"]), 4),
                          "mean_likelihood_ratio": lr["mean"], "lr_lo": lr["lo"], "lr_hi": lr["hi"],
                          "supermartingale_ok": lr["mean"] is not None and lr["mean"] <= 1.0})
    return {"n": n, "bound_full": 0.001, "reached_full_bar": rate(full_bar, n), "bound_limited": 0.01,
            "reached_limited_bar": rate(limited_bar, n),
            "full_bound_holds": wilson(full_bar, n)[1] is not None and wilson(full_bar, n)[1] <= 0.001,
            "mean_2_pow_score_end": mean_ci(lr_end), "per_template": templates}


def strata(recs: list[dict], key, order: list) -> list[dict]:
    out = []
    for v in order:
        sub = [r for r in recs if key(r) == v]
        if sub:
            s = summarize(sub)
            out.append(row_for_table(str(v), s, {"stratum": v}))
    return out


# ====================================================================== main
def plan(args, now: datetime, hotel_dirs: list[Path], demo_dirs: list[Path], ref: dict) -> tuple[list[dict], dict]:
    """Targets per persona per hotel, and the task list."""
    scale = 0.06 if args.quick else 1.0
    # total sessions wanted per persona (independent first sessions)
    want = {"genuine": 12000, "genuine_perfect": 6000, "tired_09": 12000, "tired_08": 12000, "genuine_dk": 12000,
            "coguest": 10000, "coguest_dk": 10000,
            "naive_stranger": 30000, "smart_stranger": 60000, "oracle_stranger": 30000,
            "colleague": 10000, "colleague_close": 10000, "email_holder": 12000,
            "email_holder_steer": 12000, "email_holder_steer_guess": 12000, "email_holder_dk": 12000,
            "companion": 10000, "companion_evening": 10000,
            "demo_genuine": 10000, "demo_perfect": 4000, "demo_watcher": 10000, "demo_smart_stranger": 20000}
    extra = [  # (name, persona, chooser, max_q, total)
        ("genuine@code_draw", "genuine", "code_draw", 6, 12000),
        ("smart_stranger@code_draw", "smart_stranger", "code_draw", 6, 20000),
        ("genuine@max8", "genuine", "replay", 8, 12000),
        ("smart_stranger@max8", "smart_stranger", "replay", 8, 20000),
        ("genuine@max4", "genuine", "replay", 4, 12000),
    ]
    sets = {"synthetic": hotel_dirs, "demo": demo_dirs}
    targets: dict = {}
    for set_name, dirs in sets.items():
        for d in dirs:
            hotel = HotelData(d)
            world = World(hotel, QuestionBank(), now, None)
            for p in PERSONAS.values():
                if p.hotels == set_name:
                    targets[(d.name, p.key)] = [s["stay_id"] for s in eligible_targets(p.targets, hotel, world)]
    tasks = []

    def add(name, persona, chooser, max_q, total, kind="independent", **kw):
        dirs = sets[PERSONAS[persona].hotels]
        n_t = sum(len(targets[(d.name, persona)]) for d in dirs)
        if n_t == 0:
            return
        per = max(1, math.ceil(total * scale / n_t))
        for d in dirs:
            ts = targets[(d.name, persona)]
            if not ts:
                continue
            # split a hotel's targets into chunks so the processes stay busy
            chunk = max(1, math.ceil(len(ts) / 3))
            for i in range(0, len(ts), chunk):
                tasks.append({"kind": kind, "name": name, "persona": persona, "chooser": chooser, "max_q": max_q,
                              "targets": ts[i:i + chunk], "per_target": per, "hotel": d.name.split("-")[1],
                              "data_dir": str(d), "now": iso(now), "seed": args.seed,
                              "ref": ref if persona == "oracle_stranger" else None, **kw})

    for key, total in want.items():
        add(key, key, "replay", 6, total)
    for name, persona, chooser, max_q, total in extra:
        add(name, persona, chooser, max_q, total)
    # limits: several sessions on one room in one night (targets of the first persona)
    for sc, total in (("genuine_retry", 14000), ("stranger_retry", 5000), ("genuine_after_stranger", 6000),
                      ("watcher_after_guest", 6000)):
        add(f"second:{sc}", SECOND_SCENARIOS[sc][0], "replay", 6, total, kind="second", scenario=sc)
    for d in hotel_dirs:
        hs = d.name.split("-")[1]
        common = {"hotel": hs, "data_dir": str(d), "now": iso(now), "seed": args.seed, "chooser": "replay", "max_q": 6}
        nn = max(2, math.ceil(250 * scale))
        tasks.append({"kind": "spree", "name": "spree:smart_stranger", "persona": "smart_stranger", "nights": nn, **common})
        tasks.append({"kind": "spree", "name": "spree:naive_stranger", "persona": "naive_stranger", "nights": nn, **common})
        for m in (3, 5):
            tasks.append({"kind": "guest_nights", "name": f"guest_nights:{m}", "persona": "genuine",
                          "per_night": m, "nights": max(2, math.ceil(150 * scale)), **common})
        tasks.append({"kind": "unknown", "name": "unknown_room", "n": max(5, math.ceil(150 * scale)), **common})
    tasks.sort(key=lambda t: -(len(t.get("targets", [])) * t.get("per_target", 1)))   # big first
    return tasks, targets


def http_check(a, now: datetime) -> dict:
    """Cross-check the in-process harness against the deployed path: start the real API (uvicorn hemy.api:app,
    replay mode, default response padding) on --port with a copy of the first hotel, play one perfect-recall
    session per in-house room over HTTP (the true option read from the server's sqlite state, white box), and
    compare outcome and question sequence with the in-process harness on the same copy."""
    import sqlite3
    import subprocess
    import httpx
    hotel_src = TMP / "hotels" / f"hotel-{a.seed * 1000 + 1}"
    if not hotel_src.exists():
        build_hotels([a.seed * 1000 + 1], now, TMP / "hotels")
    base = TMP / "http"
    if base.exists():
        shutil.rmtree(base)
    shutil.copytree(hotel_src, base / "hotel")
    offset = round((now - datetime.now(TZ)).total_seconds() / 60)       # hotel clock at the lockout time
    env = dict(os.environ, HEMY_MODE="replay", HEMY_DATA=str(base / "hotel"), HEMY_STATE=str(base / "state"),
               HEMY_CLOCK_OFFSET_MIN=str(offset))
    log_fh = (base / "server.log").open("w")
    proc = subprocess.Popen([sys.executable, "-m", "uvicorn", "hemy.api:app", "--host", "127.0.0.1",
                             "--port", str(a.port)], cwd=str(SRC), env=env, stdout=log_fh, stderr=subprocess.STDOUT)
    print(f"API server pid {proc.pid} on port {a.port}", flush=True)
    url = f"http://127.0.0.1:{a.port}"
    out = {"port": a.port, "server_pid": proc.pid, "hotel": hotel_src.name}
    try:
        for _ in range(100):
            try:
                hj = httpx.get(url + "/api/health", timeout=2).json()
                break
            except Exception:  # noqa: BLE001
                time.sleep(0.2)
        else:
            raise RuntimeError("server did not start")
        out["health"] = {k: hj.get(k) for k in ("mode", "model", "night")}
        stays = [s for s in HotelData(base / "hotel").in_house() if s.get("room")]
        dbp = base / "state" / "hemy.sqlite"

        def truth(sid: str) -> str:
            con = sqlite3.connect(f"file:{dbp}?mode=ro", uri=True)
            try:
                st = json.loads(con.execute("SELECT state FROM sessions WHERE sid=?", (sid,)).fetchone()[0])
            finally:
                con.close()
            return st["current"]["true_ids"][0]

        async def one(client, stay):
            r = (await client.post(url + "/api/lostkey/start", json={"room": stay["room"], "lang": "en"})).json()
            sid = r["sid"]
            q = (await client.get(url + f"/api/lostkey/{sid}/question")).json()
            n = 0
            while not q.get("done"):
                n += 1
                q = (await client.post(url + f"/api/lostkey/{sid}/answer",
                                       json={"qid": q["qid"], "option_id": truth(sid), "response_ms": 1500})).json()["next"]
            con = sqlite3.connect(f"file:{dbp}?mode=ro", uri=True)
            try:
                tr = json.loads(con.execute("SELECT trace FROM sessions WHERE sid=?", (sid,)).fetchone()[0])
            finally:
                con.close()
            return stay["stay_id"], {"outcome": q["outcome"], "n": n, "tids": [x["tid"] for x in tr]}

        async def run_all():
            async with httpx.AsyncClient(timeout=60) as client:
                return dict(await asyncio.gather(*(one(client, s) for s in stays)))

        t0 = time.perf_counter()
        via_http = asyncio.run(run_all())
        out["http_seconds"] = round(time.perf_counter() - t0, 1)
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()
        log_fh.close()
        out["server_stopped"] = proc.poll() is not None
    # the same sessions in-process (perfect taps) on a fresh copy of the same hotel
    p = PERSONAS["genuine_perfect"]
    h = Harness(base / "hotel", TMP / "state" / "http-inproc", now, f"{a.seed}/http-check", "replay", None)
    rng = random.Random(f"{a.seed}/http-check/taps")

    async def inproc():
        res = {}
        for s in stays:
            h.wipe()
            r = await h.play(s["room"], "en", lambda cur, t=s: tap(p, cur, t, h.world, rng))
            res[s["stay_id"]] = {"outcome": r["outcome"], "n": r["n"], "tids": [x[0] for x in r["trace"]]}
        return res
    try:
        via_inproc = asyncio.run(inproc())
    finally:
        h.close()
    same_outcome = sum(via_http[k]["outcome"] == via_inproc[k]["outcome"] for k in via_http)
    same_seq = sum(via_http[k]["tids"] == via_inproc[k]["tids"] for k in via_http)
    out.update(sessions=len(via_http), same_outcome=rate(same_outcome, len(via_http)),
               same_question_sequence=rate(same_seq, len(via_http)),
               outcomes_http=dict(collections.Counter(v["outcome"] for v in via_http.values())),
               outcomes_inprocess=dict(collections.Counter(v["outcome"] for v in via_inproc.values())),
               differences=[{"stay": k, "http": via_http[k], "inprocess": via_inproc[k]} for k in via_http
                            if via_http[k] != via_inproc[k]][:10],
               note="perfect-recall taps; outcomes can differ only where a question has several true answers "
                    "(the engine draws which one to show, SystemRandom in the server)")
    if a.no_write and not a.out:     # --no-write: print only
        print(json.dumps(out, ensure_ascii=False, indent=1), flush=True)
        shutil.rmtree(base / "state", ignore_errors=True)
        return out
    (OUT_DATA / "http_crosscheck.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    shutil.rmtree(base / "state", ignore_errors=True)
    # merge into the section and the write-up if they exist
    if OUT_JSON.exists():
        doc = json.loads(OUT_JSON.read_text(encoding="utf-8"))
        doc["metrics"]["http_crosscheck"] = {k: v for k, v in out.items() if k != "differences"}
        doc.setdefault("simulated_at", doc.get("generated_at"))
        doc.setdefault("files", {})["rerun_http_check"] = (f"cd src && ../.venv/bin/python tools/eval/simulate.py "
                                                         f"--seed {a.seed} --http-check --port {a.port}")
        doc["generated_at"] = datetime.now(TZ).replace(microsecond=0).isoformat()
        doc["notes"] = notes_for(doc["metrics"]) + [
            f"HTTP cross-check: {out['sessions']} perfect-recall sessions through the real API (replay, port "
            f"{a.port}, padded timing) gave the same outcome as the in-process harness in "
            f"{out['same_outcome']['k']}/{out['sessions']} rooms and the same question sequence in "
            f"{out['same_question_sequence']['k']}/{out['sessions']}."]
        finalize_doc(doc)
        OUT_JSON.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        OUT_MD.write_text(markdown(doc), encoding="utf-8")
    print(json.dumps({k: v for k, v in out.items() if k != "differences"}, indent=1), flush=True)
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--seed", type=int, default=1, help="master seed (hotels, engine draws, taps)")
    ap.add_argument("--hotels", type=int, default=16, help="generated hotels (one hotel night each)")
    ap.add_argument("--ref-hotels", type=int, default=40, help="other nights of the hotel for the oracle stranger")
    ap.add_argument("--date", default="2026-12-04", help="hotel night of the lockouts (YYYY-MM-DD)")
    ap.add_argument("--at", default="23:30", help="time of the lockouts (hotel clock)")
    ap.add_argument("--jobs", type=int, default=max(1, min(10, (os.cpu_count() or 2) - 4)))
    ap.add_argument("--quick", action="store_true", help="about 6%% of the sessions (smoke test)")
    ap.add_argument("--no-write", action="store_true",
                    help="write no file: neither the results JSON / markdown nor src/data/eval/simulation/ (scratch "
                         "hotels and state go to a temporary folder that is removed at the end)")
    ap.add_argument("--out", default="", metavar="DIR",
                    help="put every file (scratch, data files, results JSON and markdown) under DIR instead of "
                         "src/data/eval and pitch/data/results")
    ap.add_argument("--engine", action="append", default=[], metavar="ATTR=VALUE",
                    help="set an attribute on every engine after it is built, e.g. hotel_lock=stop (true/false are "
                         "booleans); see the night pass's server rules in docs/night/SERVER.md")
    ap.add_argument("--evening-server", action="store_true",
                    help="the evening's server rules: " + ", ".join(f"{k}={v}" for k, v in EVENING_SERVER.items()))
    ap.add_argument("--no-memo", action="store_true", help="plain QuestionBank and helpers (slower; same results)")
    ap.add_argument("--http-check", action="store_true",
                    help="only the cross-check through the real HTTP API (starts and stops a server on --port)")
    ap.add_argument("--port", type=int, default=8031)
    a = ap.parse_args(argv)
    global TMP, OUT_DATA, OUT_JSON, OUT_MD
    tmp_cleanup = None
    if a.out:
        base_out = Path(a.out).resolve()
        TMP, OUT_DATA = base_out / "tmp-simulate", base_out / "simulation"
        OUT_JSON, OUT_MD = base_out / "simulation.json", base_out / "simulation.md"
    elif a.no_write:
        import tempfile
        tmp_cleanup = TMP = Path(tempfile.mkdtemp(prefix="hemy-simulate-"))
    if a.evening_server:
        ENGINE_ATTRS.update(EVENING_SERVER)
    for kv in a.engine:
        k, v = kv.split("=", 1)
        ENGINE_ATTRS[k] = {"true": True, "false": False}.get(v.lower(), v)
    try:
        return _main(a)
    finally:
        if tmp_cleanup is not None:
            shutil.rmtree(tmp_cleanup, ignore_errors=True)


def _main(a) -> int:
    t_start = time.perf_counter()
    h, m = (int(x) for x in a.at.split(":"))
    now = datetime.combine(date.fromisoformat(a.date), datetime.min.time().replace(hour=h, minute=m), tzinfo=TZ)
    if a.http_check:
        TMP.mkdir(parents=True, exist_ok=True)
        if not (a.no_write and not a.out):
            OUT_DATA.mkdir(parents=True, exist_ok=True)
        http_check(a, now)
        return 0
    TMP.mkdir(parents=True, exist_ok=True)
    if not (a.no_write and not a.out):
        OUT_DATA.mkdir(parents=True, exist_ok=True)
    clear_stale_state()                                       # leftovers of an interrupted run
    hotel_seeds = [a.seed * 1000 + i for i in range(1, a.hotels + 1)]
    ref_seeds = [a.seed * 1000 + 500 + i for i in range(1, a.ref_hotels + 1)]
    print(f"hotels {hotel_seeds[0]}..{hotel_seeds[-1]}, reference {ref_seeds[0]}..{ref_seeds[-1]}, lockout at {iso(now)}",
          flush=True)
    hotel_dirs = build_hotels(hotel_seeds, now, TMP / "hotels")
    ref_dirs = build_hotels(ref_seeds, now, TMP / "hotels")
    demo_dirs = build_demo_hotels(hotel_dirs, now)
    ref = build_reference(ref_dirs, now)
    tasks, targets = plan(a, now, hotel_dirs, demo_dirs, ref)
    for t in tasks:
        t["memo"] = not a.no_memo
    print(f"{len(tasks)} tasks on {a.jobs} processes", flush=True)
    results = []
    porters = set()
    done = 0
    ctx = mp.get_context("fork")
    with ctx.Pool(a.jobs) as pool:
        for res in pool.imap_unordered(run_task, tasks):
            results.append(res)
            porters.add(res["porter"])
            done += 1
            if done % 25 == 0 or done == len(tasks):
                print(f"  {done}/{len(tasks)} tasks, {sum(len(r['records']) for r in results)} sessions, "
                      f"{time.perf_counter() - t_start:.0f} s", flush=True)
    recs_by_run: dict = collections.defaultdict(list)
    for res in results:
        recs_by_run[res["name"]].extend(res["records"])
    for k in recs_by_run:   # deterministic order whatever the scheduling
        recs_by_run[k].sort(key=lambda r: (r["hotel"], r.get("stay", ""), r.get("spree_night", 0), r.get("attempt", 0)))
    elapsed = time.perf_counter() - t_start
    report = analyse(a, now, recs_by_run, targets, hotel_dirs, sorted(porters), elapsed)
    write_outputs(a, report, recs_by_run)
    print(f"done in {time.perf_counter() - t_start:.0f} s", flush=True)
    return 0


def analyse(a, now, R: dict, targets: dict, hotel_dirs, porters: list[str], elapsed: float) -> dict:
    M: dict = {}
    personas = {}
    for key, p in PERSONAS.items():
        recs = R.get(key, [])
        if not recs:
            continue
        s = summarize(recs, families=True)
        s.update(label=p.label, entitled=p.entitled, targets=p.targets, describe=p.describe, hotels=p.hotels,
                 n_targets=sum(len(v) for (dn, pk), v in targets.items() if pk == key))
        personas[key] = s
    M["personas"] = personas
    M["table"] = [row_for_table(PERSONAS[k].label, v, {"persona": k, "entitled": PERSONAS[k].entitled})
                  for k, v in personas.items()]
    # sensitivity
    g = R.get("genuine", [])
    st = R.get("smart_stranger", [])
    night_key = lambda r: r["night"] if r["night"] < 3 else "3+"   # noqa: E731
    sens = {
        "recall": [row_for_table(PERSONAS[k].label, summarize(R[k]),
                                 {"factor": "always right" if PERSONAS[k].perfect else PERSONAS[k].recall})
                   for k in ("genuine_perfect", "genuine", "tired_09", "tired_08") if R.get(k)],
        "night_of_stay_genuine": strata(g, night_key, [1, 2, "3+"]),
        "night_of_stay_smart_stranger": strata(st, night_key, [1, 2, "3+"]),
        "party_genuine": strata(g, lambda r: r["party"], ["solo", "couple", "family"]),
        "party_smart_stranger": strata(st, lambda r: r["party"], ["solo", "couple", "family"]),
        "party_x_recall": [],
        "in_hotel_data": [row_for_table(f"{PERSONAS[k].label}, {lbl}", summarize(sub),
                                        {"persona": k, "in_hotel_events": lbl})
                          for k in ("genuine", "email_holder", "email_holder_steer", "smart_stranger")
                          for lbl, sub in (("none logged", [r for r in R.get(k, []) if r.get("events") == 0]),
                                           ("some logged", [r for r in R.get(k, []) if (r.get("events") or 0) > 0]))
                          if sub],
        "miss_model": [row_for_table("misses tap a wrong option", summarize(g)),
                       row_for_table("half of misses tap 'I don't know'", summarize(R.get("genuine_dk", [])))
                       ] if R.get("genuine_dk") else [],
        "chooser": [row_for_table(lbl, summarize(R[k]), {"run": k}) for lbl, k in (
            ("genuine, replay choice (most informative)", "genuine"),
            ("genuine, engine's random draw among the top 4", "genuine@code_draw"),
            ("smart stranger, replay choice", "smart_stranger"),
            ("smart stranger, engine's random draw", "smart_stranger@code_draw")) if R.get(k)],
        "max_questions_what_if": [row_for_table(lbl, summarize(R[k]), {"run": k, "max_questions": mq}) for lbl, k, mq in (
            ("genuine, at most 4 questions", "genuine@max4", 4),
            ("genuine, at most 6 questions (deployed)", "genuine", 6),
            ("genuine, at most 8 questions", "genuine@max8", 8),
            ("smart stranger, at most 6 questions (deployed)", "smart_stranger", 6),
            ("smart stranger, at most 8 questions", "smart_stranger@max8", 8)) if R.get(k)],
    }
    for k in ("genuine", "tired_09", "tired_08"):
        for part in ("solo", "couple", "family"):
            sub = [r for r in R.get(k, []) if r["party"] == part]
            if sub:
                sens["party_x_recall"].append(row_for_table(f"{PERSONAS[k].label}, {part}", summarize(sub),
                                                            {"factor": PERSONAS[k].recall, "party": part}))
    M["sensitivity"] = sens
    # Wald / Ville
    M["wald_check"] = {k: wald_check(R[k]) for k in ("smart_stranger", "oracle_stranger", "naive_stranger",
                                                       "smart_stranger@code_draw", "smart_stranger@max8") if R.get(k)}
    # limits
    lim = {}
    for sc in SECOND_SCENARIOS:
        recs = R.get(f"second:{sc}", [])
        if not recs:
            continue
        first = [r for r in recs if r["seq"] == 1]
        second = [r for r in recs if r["seq"] == 2]
        third = [r for r in recs if r["seq"] == 3]
        s2 = summarize(second)
        lim[sc] = {
            "first": summarize(first), "second": s2, "third": summarize(third),
            "second_full_issued": rate(sum(r["outcome"] == "FULL" for r in second), len(second)),
            "second_capped_full_to_limited": rate(sum("second_session_max_limited" in r["caps"] for r in second),
                                                  len(second)),
            "third_refused": rate(sum(r["stop"] == "blocked" and "room_session_limit" in r["caps"] for r in third),
                                  len(third)),
        }
    for nm in ("spree:smart_stranger", "spree:naive_stranger"):
        recs = R.get(nm, [])
        if not recs:
            continue
        nights = collections.defaultdict(list)
        for r in recs:
            nights[(r["hotel"], r["spree_night"])].append(r)
        n_nights = len(nights)
        att = [[r for r in v if r["persona"] != "genuine"] for v in nights.values()]
        real = [[r for r in v_ if r["stop"] != "blocked"] for v_ in att]
        keys_full = [sum(r["outcome"] == "FULL" for r in v) for v in real]
        keys_lim = [sum(r["outcome"] == "LIMITED" for r in v) for v in real]
        after = [r for v in nights.values() for r in v if r.get("after_lock")]
        lim[nm] = {
            "nights": n_nights,
            "sessions_before_lock": {"mean": round(sum(len(v) for v in real) / n_nights, 3),
                                     "p90": quantile([len(v) for v in real], 0.9),
                                     "max": max(len(v) for v in real)},
            "locked_nights": rate(sum(any(r["stop"] == "blocked" for r in v) for v in att), n_nights),
            "nights_with_full_key": rate(sum(k > 0 for k in keys_full), n_nights),
            "nights_with_any_key": rate(sum(a_ + b > 0 for a_, b in zip(keys_full, keys_lim)), n_nights),
            "full_keys_per_night": round(sum(keys_full) / n_nights, 6),
            "limited_keys_per_night": round(sum(keys_lim) / n_nights, 6),
            "genuine_after_lock_blocked": rate(sum(r["stop"] == "blocked" and "global_lock" in r["caps"]
                                                   for r in after), len(after)),
        }
    for m in (3, 5):
        recs = R.get(f"guest_nights:{m}", [])
        if not recs:
            continue
        nights = collections.defaultdict(list)
        for r in recs:
            nights[(r["hotel"], r["spree_night"])].append(r)
        n_n = len(nights)
        lim[f"guest_nights_{m}"] = {
            "lockouts_per_night": m, "nights": n_n,
            "nights_where_lock_triggered": rate(sum(sum(r["outcome"] == "HUMAN" and r["stop"] != "blocked"
                                                        for r in v) >= 3 for v in nights.values()), n_n),
            "guests_blocked_by_lock": rate(sum(r["stop"] == "blocked" for r in recs), len(recs)),
            "guests_any_key": rate(sum(r["outcome"] in ("FULL", "LIMITED") for r in recs), len(recs)),
        }
    unk = R.get("unknown_room", [])
    if unk:
        lim["unknown_room"] = {"sessions": len(unk), "human": rate(sum(r["outcome"] == "HUMAN" for r in unk), len(unk)),
                               "key_issued": rate(sum(r["outcome"] != "HUMAN" for r in unk), len(unk)),
                               "mean_questions": round(sum(r["n"] for r in unk) / len(unk), 3)}
    M["limits"] = lim
    # headline (for the deck's results slide)
    P = personas
    hl = {}
    if "genuine" in P:
        hl["genuine_any_key"] = P["genuine"]["any_key"]
        hl["genuine_full"] = P["genuine"]["full"]
        hl["genuine_human"] = P["genuine"]["human"]
        hl["genuine_mean_questions"] = P["genuine"]["questions"]["mean"]
    for k in ("genuine_perfect", "tired_08", "coguest", "companion", "colleague", "email_holder", "email_holder_steer",
              "email_holder_steer_guess", "naive_stranger", "smart_stranger",
              "oracle_stranger", "demo_genuine", "demo_watcher", "demo_smart_stranger"):
        if k in P:
            hl[f"{k}_any_key"] = P[k]["any_key"]
            hl[f"{k}_full"] = P[k]["full"]
    if "smart_stranger" in M["wald_check"]:
        w = M["wald_check"]["smart_stranger"]
        hl["wald_bound"] = 0.001
        hl["smart_stranger_reached_full_bar"] = w["reached_full_bar"]
        hl["wald_bound_holds"] = w["full_bound_holds"]
    if "stranger_retry" in lim:
        hl["second_session_full_issued"] = lim["stranger_retry"]["second_full_issued"]
    if "watcher_after_guest" in lim:
        hl["demo_watcher_after_guest_limited"] = lim["watcher_after_guest"]["second"]["limited"]
        hl["demo_watcher_after_guest_full"] = lim["watcher_after_guest"]["second_full_issued"]
    if "spree:smart_stranger" in lim:
        hl["attacker_nights_with_any_key"] = lim["spree:smart_stranger"]["nights_with_any_key"]
    if "genuine" in P:
        hl["genuine_full_booking_only_share_of_full"] = P["genuine"]["full_booking_only_share_of_full"]
    M["headline"] = hl
    n_total = sum(len(v) for v in R.values())
    hotels_info = []
    for d in hotel_dirs:
        hd = HotelData(d)
        ih = hd.in_house()
        hotels_info.append({"seed": int(d.name.split("-")[1]), "in_house": len(ih),
                            "solo": sum(party_kind(s) == "solo" for s in ih),
                            "couple": sum(party_kind(s) == "couple" for s in ih),
                            "family": sum(party_kind(s) == "family" for s in ih)})
    M["setup"] = {
        "hotels": hotels_info, "lockout_at": iso(now), "hotel_night": hotel_night(now).isoformat(),
        "seed": a.seed, "reference_hotels": a.ref_hotels, "porter": porters,
        "engine": "hemy.engine.LostKeyEngine (unmodified; seeded random.Random instead of SystemRandom)",
        "bars_bits": {"full": round(FULL_AT, 4), "limited": round(LIMITED_AT, 4), "human": round(HUMAN_AT, 4),
                      "weight_cap": round(config.WEIGHT_CAP, 4)},
        "max_questions": 6, "sessions_per_room_night": config.SESSIONS_PER_ROOM_NIGHT,
        "global_failed_lock": config.GLOBAL_FAILED_LOCK,
        "code_sha256_12": {f: _sha(SRC / f) for f in CODE_FILES},
        "runtime_seconds": round(elapsed, 1), "processes": a.jobs, "quick": bool(a.quick),
    }
    return {"n_total": n_total, "metrics": M}


ASSUMPTIONS = [
    "Synthetic hotels from src/tools/gen_hotel.py (40 rooms, about 30 stays in house), one hotel night each; every "
    "lockout happens at the same hotel-clock time and the hotel data holds everything logged before it.",
    "Answers by tap only: no free text, voice or remarks, so Apertus's label and screen jobs are not exercised "
    "here (see the porter evaluation). The question choice is the replay porter's (most informative eligible "
    "template); a sensitivity run uses the engine's own random draw among the top 4.",
    "Genuine guest: right with probability p_guest of the template in questions.yaml (x0.9 or x0.8 when tired); a "
    "miss taps a wrong option at random, as the weights assume (P(wrong | guest) = 1 - p_guest). Sensitivity: half "
    "of the misses tap 'I don't know' instead.",
    "Registered co-guest: p_guest x a factor per question (booking details 0.7; check-out day, breakfast, party "
    "1.0; check-in time 0.9; bar, restaurant, room service, charges 0.85; requests 0.7; Hemy topic 0.6).",
    "Naive stranger: a uniform tap among the shown options. Smart stranger: knows the room number and the party "
    "(solo, couple, family) and taps the shown option that is most common among the hotel's comparable current "
    "stays of that kind (ties at random). Oracle stranger: the same with the statistics of 40 other nights of the "
    "hotel for the same room type and party.",
    "Colleague: targets company bookings; knows check-out day, channel and breakfast as well as the guest does "
    "(p_guest), guesses everything else like the smart stranger. Variant 'travelled together': also arrival "
    "window, check-in time, price band and party.",
    "Unregistered companion: targets stays with minibar or bar activity tonight; knows tonight's minibar and bar "
    "facts as well as the guest does, nothing from earlier nights; guesses the rest like the smart stranger. "
    "Variant: also tonight's restaurant and room service and where things were charged.",
    "E-mail holder: reads the booking confirmation at the kiosk and is right 98% of the time on check-out day, "
    "channel, price band, party, breakfast, special request, arrival time and card (worst case: an e-mail showing all "
    "of these); guesses the rest like the smart stranger.",
    "Steering e-mail holder: says six remarks while the first question is on screen (the kiosk draws it right after "
    "the start); in replay mode the keyword rules turn each into 'skip this family' (minibar, bar, restaurant, room "
    "service, requests, Hemy chat; charges cannot be skipped). Live, Apertus screens remarks and the code then still "
    "needs a negation, so live behaviour can differ. One variant taps 'I don't know' on anything not in the e-mail, "
    "the other guesses the most common answer.",
    "Live demo: copies of the same hotels with 6 desk guests each, checked in through the real desk code at "
    "17:00–20:30 with one minibar item, a bar order, a wake-up call and one question to Hemy (items drawn with the "
    "generator's popularity). The watcher knows all of tonight's events, the check-out day and the party.",
    "Recall priors (p_guest) are the team's assumptions in questions.yaml, not measured; the desk test measures "
    "the action families for real.",
    "These personas were written by the evaluating agent with full view of the system (author_tool: claude): a "
    "simulation under stated assumptions, not a blind test.",
]


def write_outputs(a, report: dict, R: dict) -> None:
    M = report["metrics"]
    if a.no_write and not a.out:      # nothing at all (before the night pass the data files were still written)
        print(json.dumps(M.get("headline", {}), ensure_ascii=False, indent=1), flush=True)
        return
    # persona specs (the corpus definition)
    spec = {"author_tool": "claude", "note": "simulation personas, not a blind test set",
            "personas": {k: asdict(p) for k, p in PERSONAS.items()},
            "coguest_factors": {"template": COGUEST_TEMPLATE, "family": COGUEST_FAMILY},
            "setup": M["setup"]}
    (OUT_DATA / "personas.json").write_text(json.dumps(spec, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    # every session (no traces)
    cols = ["run", "scenario", "persona", "chooser", "max_q", "hotel", "stay", "room", "party", "night", "room_type",
            "events", "skipped", "seq", "attempt", "spree_night", "outcome", "n", "score", "stop", "caps"]
    with gzip.open(OUT_DATA / "sessions.csv.gz", "wt", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(cols)
        for run in sorted(R):
            for r in R[run]:
                w.writerow([("|".join(r.get(c) or []) if c == "caps" else r.get(c, "")) for c in cols])
    # the deck's "ten thousand nights": 10,000 independent first sessions per persona (all if fewer)
    with (OUT_DATA / "ten_thousand_nights.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["night", "persona", "hotel", "party", "night_of_stay", "outcome", "n_questions", "score_bits",
                    "stop_rule", "path_bits", "answers", "families"])
        for key in ("genuine", "tired_08", "coguest", "smart_stranger", "naive_stranger", "companion", "colleague",
                    "email_holder", "email_holder_steer", "demo_genuine", "demo_watcher"):
            recs = list(R.get(key, []))
            random.Random(f"{a.seed}/ten-thousand/{key}").shuffle(recs)
            for i, r in enumerate(recs[:10000], 1):
                w.writerow([i, key, r["hotel"], r["party"], r["night"], r["outcome"], r["n"], f"{r['score']:.2f}",
                            r["stop"], ";".join(f"{x[4]:.2f}" for x in r["trace"]), "".join(x[2] for x in r["trace"]),
                            ";".join(x[1] for x in r["trace"])])
    (OUT_DATA / "summary.json").write_text(json.dumps(M, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    if a.no_write:
        return
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    now = datetime.now(TZ).replace(microsecond=0).isoformat()
    notes = notes_for(M)
    doc = {"section": SECTION, "generated_at": now, "mode": "replay", "model": "none (replay mode: no model is called)",
           "n": report["n_total"], "assumptions": ASSUMPTIONS, "metrics": M, "notes": notes,
           "files": {"code": "src/tools/eval/simulate.py", "data": "src/data/eval/simulation/",
                     "ten_thousand_nights_csv": "src/data/eval/simulation/ten_thousand_nights.csv",
                     "sessions_csv_gz": "src/data/eval/simulation/sessions.csv.gz",
                     "rerun": f"cd src && ../.venv/bin/python tools/eval/simulate.py --seed {a.seed}"
                              + (" --quick" if a.quick else "")}}
    finalize_doc(doc)
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    OUT_MD.parent.mkdir(parents=True, exist_ok=True)
    OUT_MD.write_text(markdown(doc), encoding="utf-8")
    print(f"wrote {OUT_JSON}\nwrote {OUT_MD}\nwrote {OUT_DATA}/", flush=True)


def _r(x: dict, d: int | None = None) -> str:
    """'12.3% [11.0–13.6]'; small rates get more decimals so an upper limit never shows as 0.0."""
    if d is None:
        d = 1 if x["hi"] >= 0.01 else 2 if x["hi"] >= 0.001 else 3
    return f"{100 * x['rate']:.{d}f}% [{100 * x['lo']:.{d}f}–{100 * x['hi']:.{d}f}]"


def finalize_doc(doc: dict) -> dict:
    """Top-level fields the deck reads first: author_tool and a short headline list (each with n and a Wilson
    95% interval), plus derived estimates that are labelled as such."""
    M = doc["metrics"]
    P, W, L = M.get("personas", {}), M.get("wald_check", {}), M.get("limits", {})
    doc["author_tool"] = ("claude (eval agent) wrote the personas and this script; system under test: the real "
                          "lost-key engine in replay mode (no model)")
    hl = []
    if "genuine" in P:
        g = P["genuine"]
        hl.append(f"Genuine guest (recall priors): any key {_r(g['any_key'])}, full key {_r(g['full'])}, "
                  f"n={g['n']}, mean {g['questions']['mean']:.1f} questions.")
    if "genuine_perfect" in P:
        hl.append(f"Even a guest who never errs gets a full key in {_r(P['genuine_perfect']['full'])} of synthetic "
                  "stays (the rest a key until 07:00): six questions cannot always reach the bar.")
    if "tired_08" in P:
        hl.append(f"Very tired guest (recall x0.8): any key {_r(P['tired_08']['any_key'])}.")
    if "smart_stranger" in W:
        w = W["smart_stranger"]["reached_full_bar"]
        hl.append(f"Smart stranger: full key in {w['k']} of {w['n']} sessions (95% upper limit "
                  f"{100 * w['hi']:.3f}%; the promised bound is 0.1%)"
                  + (f"; a key until 07:00 in {_r(P['smart_stranger']['limited'])}." if "smart_stranger" in P
                     else "."))
    for k, lbl in (("naive_stranger", "Stranger tapping at random"),
                   ("oracle_stranger", "Stranger who knows the typical answer per room type and party")):
        if k in W:
            w = W[k]
            e2 = w["mean_2_pow_score_end"]
            hl.append(f"{lbl}: full key in {w['reached_full_bar']['k']} of {w['reached_full_bar']['n']} sessions "
                      f"({_r(w['reached_full_bar'])}); mean 2^score at the end {e2['mean']:.2f} "
                      f"[{e2['lo']:.2f}–{e2['hi']:.2f}]"
                      + (" (above 1: on some questions this attacker beats the stranger model, so the 1-in-1000 "
                         "promise does not cover it by theory, only by this count)." if e2["lo"] > 1 else "."))
    for k, lbl in (("companion", "Companion who was there tonight"), ("email_holder", "Booking e-mail holder"),
                   ("email_holder_steer", "Booking e-mail holder who says they used nothing in the hotel"),
                   ("colleague", "Colleague in the same hotel")):
        if k in P:
            hl.append(f"{lbl}: any key {_r(P[k]['any_key'])}, full key {_r(P[k]['full'])}.")
    ih = [r for r in M.get("sensitivity", {}).get("in_hotel_data", []) if r.get("persona") == "email_holder"
          and r.get("in_hotel_events") == "none logged"]
    if ih:
        hl.append(f"Booking e-mail holder on a stay with nothing logged in the hotel yet: any key {_r(ih[0]['any_key'])}, "
                  f"full key {_r(ih[0]['full'])} (n={ih[0]['n']}).")
    if "demo_genuine" in P:
        d = P["demo_genuine"]
        hl.append(f"Demo desk guest: any key {_r(d['any_key'])}, full key {_r(d['full'])}.")
    if "watcher_after_guest" in L:
        x = L["watcher_after_guest"]
        hl.append(f"Teammate who watched, after the guest's own session: full key {x['second_full_issued']['k']} of "
                  f"{x['second_full_issued']['n']}, key until 07:00 {_r(x['second']['limited'])}.")
    if "demo_watcher" in P:
        hl.append(f"The same watcher as the room's first session: full key {_r(P['demo_watcher']['full'])}.")
    if "stranger_retry" in L:
        x = L["stranger_retry"]["second_full_issued"]
        hl.append(f"Second session on a room in one night: full key {x['k']} of {x['n']} (capped at a key until 07:00).")
    if "spree:smart_stranger" in L:
        x = L["spree:smart_stranger"]
        hl.append(f"Stranger trying room after room: self-service locks after {x['sessions_before_lock']['mean']:.1f} "
                  f"sessions; nights with any key {_r(x['nights_with_any_key'])} (n={x['nights']} nights).")
    doc["headline"] = hl
    # derived (not simulated): the desk acceptance test "5 of 5 genuine guests get a key", if sessions are independent
    if "demo_genuine" in P:
        a = P["demo_genuine"]["any_key"]
        est = {"estimate": round(a["rate"] ** 5, 4), "lo": round(a["lo"] ** 5, 4), "hi": round(a["hi"] ** 5, 4),
               "basis": "demo_genuine any-key rate to the 5th power (independent guests); an estimate, not simulated"}
        M["derived"] = {"five_of_five_desk_guests_get_a_key": est}
        if "demo_perfect" in P:
            M["derived"]["five_of_five_if_recall_perfect"] = round(P["demo_perfect"]["any_key"]["rate"] ** 5, 4)
        notes = [n for n in doc.get("notes", []) if not n.startswith("Derived")]
        notes.append(f"Derived (not simulated): if desk guests behave like demo_genuine, all 5 of 5 get a key with "
                     f"probability about {100 * est['estimate']:.0f}% [{100 * est['lo']:.0f}–{100 * est['hi']:.0f}]"
                     + (f"; with perfect recall {100 * M['derived']['five_of_five_if_recall_perfect']:.0f}%."
                        if "demo_perfect" in P else "."))
        doc["notes"] = notes
    return doc


def notes_for(M: dict) -> list[str]:
    P, W, L = M["personas"], M["wald_check"], M["limits"]
    out = []
    if "genuine" in P:
        g = P["genuine"]
        out.append(f"Genuine guest: any key {pct(g['any_key'])}, full key {pct(g['full'])}, mean "
                   f"{g['questions']['mean']} questions.")
    if "smart_stranger" in W:
        w = W["smart_stranger"]
        e2 = w["mean_2_pow_score_end"]
        out.append(f"Wald/Ville check: the smart stranger reached the full bar in {pct(w['reached_full_bar'], 3)} of "
                   f"sessions; the bound is 0.1%; the 95% upper limit is "
                   f"{'below' if w['full_bound_holds'] else 'not below'} it. Mean 2^score at the end "
                   f"{e2['mean']:.2f} [{e2['lo']:.2f}–{e2['hi']:.2f}] (Ville's bound needs at most 1).")
    if "oracle_stranger" in W:
        w = W["oracle_stranger"]
        e2 = w["mean_2_pow_score_end"]
        out.append(f"Stranger who knows the typical answer for each room type and party (from 40 other generated "
                   f"hotels): full bar in {pct(w['reached_full_bar'], 3)}, still under 0.1%, but mean 2^score at the "
                   f"end {e2['mean']:.2f} [{e2['lo']:.2f}–{e2['hi']:.2f}]"
                   + ("; above 1, so the stranger model in questions.yaml underestimates this attacker on some "
                      "questions and the 1-in-1000 is held by this count, not by the theory." if e2["lo"] > 1 else "."))
    for k, lbl in (("smart_stranger", "smart stranger (knows whether the room is solo, couple or family)"),
                   ("oracle_stranger", "stranger who knows the typical answers")):
        if k not in W:
            continue
        bad = [t for t in W[k]["per_template"]
               if t["answers"] >= 100 and t["lr_lo"] is not None and t["lr_lo"] > 1.0]
        if bad:
            out.append(f"Questions where the {lbl} beats the stranger model (mean likelihood ratio of an answer above 1 "
                       f"at the 95% lower limit): "
                       + ", ".join(f"{t['template']} (right {100 * t['right']['rate']:.0f}% vs model "
                                   f"{100 * t['model_p_stranger_mean']:.0f}%)" for t in bad) + ".")
    for k in ("companion", "colleague", "email_holder", "email_holder_steer", "email_holder_steer_guess"):
        if k in P:
            out.append(f"{P[k]['label']}: any key {pct(P[k]['any_key'])}, full key {pct(P[k]['full'])}.")
    if "genuine" in P and P["genuine"]["full"]["k"]:
        g = P["genuine"]
        out.append(f"Full keys of the genuine guest that rest on booking or room answers alone (no right answer about "
                   f"anything that happened in the hotel): {pct(g['full_booking_only_share_of_full'])} of full keys.")
    if "email_holder" in P:
        e = P["email_holder"]
        if "email_holder_steer" in P:
            st = P["email_holder_steer"]
            out.append(f"Remarks steer the questions: an e-mail holder who says during the first question that they "
                       f"used nothing in the hotel (six remarks, each makes the engine skip a family; nothing checks "
                       f"them) gets a key in {pct(st['any_key'])} of sessions instead of {pct(e['any_key'])}; "
                       f"full key {pct(st['full'])}. The key until 07:00 sends 'Was this you?' to the guest.")
        out.append(f"E-mail holder: full key {pct(e['full'])}, any key {pct(e['any_key'])}; "
                   f"{pct(e['full_booking_only_share_of_full'])} of its full keys rest on booking answers alone (the "
                   f"rest needed a lucky guess about the hotel). A rule 'a full key needs at least one right in-hotel "
                   f"answer' would cap those at the key until 07:00 (not simulated: it is not in the engine).")
    return out


def _tab(rows: list[dict], first: str = "label") -> str:
    hdr = "| | n | full key | key until 07:00 | night manager | any key | mean / p90 questions |\n|---|---|---|---|---|---|---|\n"
    body = ""
    for r in rows:
        body += (f"| {r[first]} | {r['n']} | {pct(r['full'])} | {pct(r['limited'])} | {pct(r['human'])} | "
                 f"{pct(r['any_key'])} | {r['mean_questions']} / {r['p90_questions']} |\n")
    return hdr + body


def markdown(doc: dict) -> str:
    M = doc["metrics"]
    P, W, L, S = M["personas"], M["wald_check"], M["limits"], M["sensitivity"]
    su = M["setup"]
    lines = [
        "# Persona simulation of the lost-key check",
        "",
        f"Generated {doc['generated_at']} by `src/tools/eval/simulate.py --seed {su['seed']}` "
        f"({'quick run' if su['quick'] else 'full run'}, {doc['n']} sessions, {su['runtime_seconds']} s on "
        f"{su['processes']} processes). Mode: replay (no model). Results for the deck: "
        "`pitch/data/results/simulation.json`.",
        "",
        *([ "## Headline", ""] + [f"- {h}" for h in doc.get("headline", [])] + [""] if doc.get("headline") else []),
        "## What was run",
        "",
        f"- The real engine (`hemy.engine.LostKeyEngine`, `questions.yaml`, `hemy.store`) with `{', '.join(su['porter'])}`; "
        "only its random source is seeded. Answers by tap only.",
        f"- {len(su['hotels'])} generated hotels (seeds {su['hotels'][0]['seed']}–{su['hotels'][-1]['seed']}), "
        f"lockouts at {su['lockout_at']} (hotel night {su['hotel_night']}); every independent session starts on a "
        "fresh night (no counters, no used questions).",
        "- Personas tap with a stated rule (below); the simulator reads the true option from the session state "
        "(white box). Not a blind test: the personas were written with full view of the system "
        "(author_tool: claude).",
        "",
        "## Results per persona (Wilson 95% intervals)",
        "",
        _tab([r for r in M["table"] if not r["persona"].startswith("demo_")]),
        "",
        "Stop rules (share of sessions): " + "; ".join(
            f"{P[k]['label']}: " + ", ".join(f"{s} {100 * v['rate']:.1f}%" for s, v in P[k]["stop_rules"].items()
                                             if v["rate"])
            for k in ("genuine", "smart_stranger") if k in P) + ".",
        "",
        "## Wald / Ville check",
        "",
        "If the stranger model behind the weights is honest, a guesser reaches the full bar (log2 1000 bits) with "
        "probability at most 1/1000, however many questions are asked, and E[2^score] stays at most 1.",
        "",
        "| attacker | sessions | reached full bar | bound | 95% upper limit below the bound | E[2^score] at the end |",
        "|---|---|---|---|---|---|",
    ]
    for k, w in W.items():
        e = w["mean_2_pow_score_end"]
        shown = ("yes" if w["full_bound_holds"] else
                 "not shown (too few sessions)" if w["reached_full_bar"]["k"] == 0 else "no")
        lines.append(f"| {k} | {w['n']} | {pct(w['reached_full_bar'], 3)} | 0.1% | {shown} | "
                     f"{e['mean']} [{e['lo']}–{e['hi']}] |")
    lines += ["", "Per question, smart stranger, the 15 most asked (mean likelihood ratio 2^delta per answer; above 1 "
              "means this guesser beats the model on that question; all questions are in the JSON):", "",
              "| template | answers | right (observed) | model p_stranger (mean) | mean 2^delta [95%] |",
              "|---|---|---|---|---|"]
    for t in (W.get("smart_stranger") or {}).get("per_template", [])[:15]:
        lines.append(f"| {t['template']} | {t['answers']} | {pct(t['right'])} | {t['model_p_stranger_mean']} | "
                     f"{t['mean_likelihood_ratio']} [{t['lr_lo']}–{t['lr_hi']}] |")
    if "oracle_stranger" in W:
        lines += ["", "Oracle stranger, questions where it beats the model (lower 95% limit of the mean ratio above 1): "
                  + (", ".join(f"{t['template']} ({t['mean_likelihood_ratio']})" for t in W["oracle_stranger"]["per_template"]
                               if t["lr_lo"] is not None and t["lr_lo"] > 1.0 and t["answers"] >= 100) or "none") + "."]
    demo = [r for r in M["table"] if r["persona"].startswith("demo_")]
    if demo:
        lines += ["", "## The live demo (desk guests with tonight's four events)", "",
                  "Copies of the same hotels with 6 desk guests each, checked in through the real desk code "
                  "(17:00–20:30, one minibar item, a bar order, a wake-up call, one question to Hemy; a desk booking "
                  "has no channel, card, price band or arrival window). Independent first sessions:", "",
                  _tab(demo)]
    lines += ["", "## Sensitivity", "", "Recall (genuine guest; the first row always taps the true option):", "",
              _tab(S["recall"]), "",
              "Night of the stay at the lockout (genuine guest):", "", _tab(S["night_of_stay_genuine"]), "",
              "Party (genuine guest):", "", _tab(S["party_genuine"]), "",
              "Party (smart stranger):", "", _tab(S["party_smart_stranger"]), "",
              "Stays with nothing logged in the hotel yet (no minibar, till, request or Hemy chat entry) against the "
              "rest:", "", _tab(S["in_hotel_data"]), ""]
    if S.get("miss_model"):
        lines += ["What a guest does when they do not remember:", "", _tab(S["miss_model"]), ""]
    if S.get("chooser"):
        lines += ["Who chooses the question:", "", _tab(S["chooser"]), ""]
    if S.get("max_questions_what_if"):
        lines += ["What if the session allowed fewer or more questions (not the deployed setting; same engine, "
                  "MAX_QUESTIONS changed in memory):", "", _tab(S["max_questions_what_if"]), ""]
    lines += ["## Limits", ""]
    for sc, lbl in (("genuine_retry", "Genuine guest whose first session ended with the night manager tries again"),
                    ("stranger_retry", "Smart stranger tries the same room twice"),
                    ("genuine_after_stranger", "Genuine guest after a stranger already tried their room"),
                    ("watcher_after_guest", "Demo: a teammate who watched tries the room after the guest's own "
                                            "session")):
        if sc in L:
            x = L[sc]
            lines.append(f"- {lbl}: second session full key {pct(x['second_full_issued'])}, key until 07:00 "
                         f"{pct(x['second']['limited'])}, night manager {pct(x['second']['human'])}; full bar reached "
                         f"but capped to LIMITED {pct(x['second_capped_full_to_limited'])}; a third session refused "
                         f"{pct(x['third_refused'])}.")
    for nm, lbl in (("spree:smart_stranger", "Smart stranger trying room after room in one night"),
                    ("spree:naive_stranger", "Naive stranger trying room after room in one night")):
        if nm in L:
            x = L[nm]
            lines.append(f"- {lbl}: {x['sessions_before_lock']['mean']} sessions before self-service locks "
                         f"(max {x['sessions_before_lock']['max']}); nights with any key {pct(x['nights_with_any_key'], 2)}, "
                         f"with a full key {pct(x['nights_with_full_key'], 2)}; the next genuine guest is blocked "
                         f"{pct(x['genuine_after_lock_blocked'])} (until staff reset).")
    for m in (3, 5):
        k = f"guest_nights_{m}"
        if k in L:
            x = L[k]
            lines.append(f"- {m} genuine lockouts in one night, no attacker: the lock triggers in "
                         f"{pct(x['nights_where_lock_triggered'])} of nights; guests blocked by it "
                         f"{pct(x['guests_blocked_by_lock'])}.")
    if "unknown_room" in L:
        x = L["unknown_room"]
        lines.append(f"- Unknown or empty room (decoy questions): night manager {pct(x['human'])}, key issued "
                     f"{pct(x['key_issued'])}.")
    hc = M.get("http_crosscheck")
    if hc:
        lines += ["", "## Cross-check through the real HTTP API", "",
                  f"{hc['sessions']} perfect-recall sessions (one per room of hotel {hc['hotel']}) through "
                  f"`uvicorn hemy.api:app` in replay mode on port {hc['port']} with the default response padding "
                  f"({hc['http_seconds']} s, all sessions in parallel): same outcome as the in-process harness "
                  f"{pct(hc['same_outcome'])}, same question sequence {pct(hc['same_question_sequence'])}. "
                  f"Server stopped: {hc['server_stopped']}."]
    lines += ["", "## Assumptions", ""] + [f"- {s}" for s in doc["assumptions"]]
    lines += ["", "## Notes", ""] + [f"- {s}" for s in doc["notes"]]
    lines += ["", "## Files", "",
              "- `src/data/eval/simulation/ten_thousand_nights.csv`: 10,000 independent sessions per persona "
              "(genuine, tired_08, coguest, smart_stranger, naive_stranger, companion, colleague, email_holder, "
              "email_holder_steer, demo_genuine, demo_watcher); columns night, "
              "persona, hotel, party, night_of_stay, outcome, n_questions, score_bits, stop_rule, path_bits (score "
              "after each answer, `;`), answers (R right, W wrong, D don't know), families.",
              "- `src/data/eval/simulation/sessions.csv.gz`: every simulated session (all runs, no traces).",
              "- `src/data/eval/simulation/summary.json`: all metrics; `personas.json`: the persona rules.",
              f"- Re-run: `{doc['files']['rerun']}`"
              + (f", then the HTTP cross-check: `{doc['files']['rerun_http_check']}`."
                 if doc["files"].get("rerun_http_check") else "."), ""]
    return "\n".join(lines)


if __name__ == "__main__":
    raise SystemExit(main())
