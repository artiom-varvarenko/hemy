"""Question bank: eligibility, options (true answer among decoys) and weights in bits.

The maths (contract section 7, brief section 4):
  k            number of options shown (without "I don't know")
  share(v)     share of comparable current stays (other in-house stays that pass the same eligibility
               rules) whose answer includes v, smoothed toward uniform over the U possible answers:
               share = (count + ALPHA/U) / (n + ALPHA)        (n = number of comparable stays)
  p_stranger   max(1/k, share(v)), at most 0.99: the chance that someone who is not the guest taps v
  p_guest      recall prior of the template (questions.yaml)
  right        +log2(p_guest / p_stranger), capped at log2(20), never below 0
  wrong        log2((1 - p_guest) / (1 - p_stranger)), never above 0
  don't know   0 (but the template counts as asked)
  info         expected evidence a genuine guest adds = p_guest*right + (1-p_guest)*wrong
               (the Kullback-Leibler divergence of the two answer models); used to rank templates.
               With HEMY_RANK=average (night pass, not the default) it is averaged over tonight's comparable
               stays, so the order of the questions is the same for every guest and says nothing about the answer.
A template is asked at most once per stay; templates related by `excludes` (either way) are not asked in the
same stay, in any session (they are about the same fact: their evidence would not be independent, and the
second would show what the first one's answer was).
"""
from __future__ import annotations

import math
import os
import random
import re
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

import yaml

from . import config
from .config import WEIGHT_CAP, parse_ts
from .i18n import LANGS, banned_terms_in, fold, value_label

ALPHA = 1.0            # smoothing mass toward uniform for tiny samples
P_STRANGER_MAX = 0.99


def setting(name: str, default: str, allowed: tuple[str, ...]) -> str:
    """A setting of the night pass (environment, read at every use; an unknown value means the default).
    The second value of each pair gives the behaviour of the evening of 4 Dec (docs/night/SCORING.md)."""
    v = os.environ.get(name, "").strip().lower()
    return v if v in allowed else default


# Settings read in this file (the default first; for the others the evening's value is named):
#   HEMY_RANK=own|average                rank and filter questions by this guest's own true answer (the evening,
#                                        kept: "average" cost genuine guests 2.6 points of keys in simulation with
#                                        six questions, more than the 2 allowed; with the extra questions 1.3, but
#                                        it nearly halves keys until check-out and a desk guest with only right
#                                        answers then ends with a night key), or by the template's average
#                                        information over tonight's comparable stays (the same for every guest:
#                                        F10's fix; docs/night/SCORING.md, Q7)
#   HEMY_EXCLUDES=stay|session           exclusions between related questions both ways and across all sessions
#                                        of the stay, or one way within one session (F13, F5)
#   HEMY_LONG_STAY_CHECKOUT=skip|replace  no check-out-day question when the departure is not among the days
#                                        shown, or the departure replaces the last day shown (F12)
#   HEMY_BREAKFAST=last|normal           the two-option breakfast question only when no other question is left (F9)
RANK_DEFAULT = "own"
RANK_LAST = frozenset({"breakfast"})    # binary, adds under one bit: asked only when nothing better is left
# "I did not use ..." remarks (F6): a remark is an answer to "did you use it?". A guest who used a service says
# otherwise in about one case of ten (the recall of the minibar and restaurant questions).
REMARK_P_GUEST = 0.9

DRINKS = {"Rivella", "Coca-Cola", "Mineral water", "Orange juice", "Beer (Feldschlösschen)", "White wine (Chasselas)"}
TIME_WINDOWS = ["before 18:00", "18:00–20:00", "20:00–22:00", "after 22:00"]
MINIBAR_CATS = ["mb:nothing", "mb:drinks", "mb:snacks", "mb:both"]
OUTLETS = ["bar", "restaurant", "room_service"]
CHARGE_COMBOS = ["ch:none", "ch:bar", "ch:restaurant", "ch:room_service", "ch:bar+restaurant", "ch:bar+room_service",
                 "ch:restaurant+room_service", "ch:bar+restaurant+room_service"]
MEALS = ["meal:lunch|0", "meal:dinner|0", "meal:lunch|1", "meal:dinner|1", "meal:lunch|2", "meal:dinner|2"]
PARTIES = ["party:1|0", "party:2|0", "party:1|1", "party:2|1", "party:2|2"]
DESTS = ["dest:airport", "dest:station", "dest:badischer", "dest:city_centre", "dest:messe"]
VIEWS = ["view:courtyard", "view:street", "view:rhine", "view:garden"]
BEDS = ["beds:one_single", "beds:one_double", "beds:two_single", "beds:double_sofa"]


@dataclass
class Template:
    id: str
    family: str
    kind: str
    text: dict[str, str]
    eligible: list[str] = field(default_factory=lambda: ["always"])
    options: int = 5
    layout: str = "shuffle"
    p_guest: float = 0.9
    excludes: list[str] = field(default_factory=list)
    ask: bool = True
    summary: str = ""
    source: str = ""
    answer: str = "tap_one"
    step_min: int = 30
    p_stranger_min: float = 0.0   # public facts (room features): a stranger can know them from the room number

    def public(self) -> dict:
        """What the porter may see: id, family and texts (never an answer)."""
        return {"id": self.id, "family": self.family, "text": dict(self.text)}


@dataclass
class Ctx:
    """What a computation may look at: the hotel data and the hotel clock's 'now'."""
    hotel: Any            # store.HotelData
    now: datetime

    @property
    def night(self) -> date:
        return config.hotel_night(self.now)

    @property
    def catalog(self) -> dict:
        return self.hotel.catalog


@dataclass
class Candidate:
    template: Template
    truths: list[str]
    info_bits: float
    k: int


# ====================================================================== the bank
class QuestionBank:
    def __init__(self, path: Path | None = None):
        path = path or (config.SRC_DIR / "questions.yaml")
        raw = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
        self.min_info = float(raw.get("min_info_bits", 0.15))
        self.families: list[str] = list(raw.get("families", []))
        self.templates: dict[str, Template] = {}
        self.problems: list[str] = []
        for t in raw["templates"]:
            tpl = Template(
                id=t["id"], family=t["family"], kind=t["kind"], text=t["text"],
                eligible=list(t.get("eligible", ["always"])), options=int(t.get("options", 5)),
                layout=t.get("layout", "shuffle"), p_guest=float(t.get("p_guest", 0.9)),
                excludes=list(t.get("excludes", [])), ask=bool(t.get("ask", True)),
                summary=t.get("summary", ""), source=t.get("source", ""), answer=t.get("answer", "tap_one"),
                step_min=int(t.get("step_min", 30)), p_stranger_min=float(t.get("p_stranger_min", 0.0)))
            bad = self._content_problems(tpl)
            if bad:   # banned-content check: a template that fails is never loaded
                self.problems.append(f"{tpl.id}: {bad}")
                continue
            self.templates[tpl.id] = tpl

    @staticmethod
    def _content_problems(t: Template) -> list[str]:
        out = []
        for lang in LANGS:
            if not t.text.get(lang):
                out.append(f"missing text {lang}")
            else:
                out += [f"{lang}:{w}" for w in banned_terms_in(t.text[lang])]
        if not (0.5 < t.p_guest < 1.0):
            out.append("p_guest out of range")
        return out

    def get(self, tid: str) -> Template | None:
        return self.templates.get(tid)

    # ---------------------------------------------------------------- eligibility
    def rule_ok(self, rule: str, stay: dict, logs: dict) -> bool:
        if rule == "always":
            return True
        if rule == "solo":
            return is_solo(stay)
        if rule == "checked_in":
            return bool(stay.get("checked_in_at"))
        if rule == "has_minibar":
            return bool(logs["minibar"])
        if rule == "has_minibar_drink":
            return any(r.get("item") in DRINKS for r in logs["minibar"])
        if rule == "has_minibar_snack":
            return any(r.get("item") not in DRINKS for r in logs["minibar"])
        if rule in ("has_bar", "has_restaurant", "has_room_service"):
            outlet = rule[4:]
            return any(r.get("outlet") == outlet and r.get("items") for r in logs["pos"])
        if rule == "has_requests":
            return bool(logs["requests"])
        if rule.startswith("has_request:"):
            return any(r.get("kind") == rule.split(":", 1)[1] for r in logs["requests"])
        if rule == "has_hemy_topics":
            return bool(logs["hemy_checkin"])
        if rule.startswith("has_field:"):
            v = stay.get(rule.split(":", 1)[1])
            return v is not None and v != "" and v != []
        return False

    def applies(self, t: Template, stay: dict, logs: dict, ctx: Ctx) -> list[str]:
        """The true answers of template t for this stay, or [] if t does not apply."""
        if not all(self.rule_ok(r, stay, logs) for r in t.eligible):
            return []
        return values(t, stay, logs, ctx)

    def population(self, t: Template, stay: dict | None, ctx: Ctx) -> list[list[str]]:
        """Answers of the comparable current stays (in-house, same eligibility), leaving this stay out."""
        out = []
        sid = stay.get("stay_id") if stay else None
        for s in ctx.hotel.in_house():
            if s.get("stay_id") == sid:
                continue
            v = self.applies(t, s, ctx.hotel.logs_for(s), ctx)
            if v:
                out.append(v)
        return out

    def blocked_by(self, asked: set[str], session_asked: set[str] | None = None,
                   shown: set[str] | None = None) -> set[str]:
        """Templates not to ask because a related one was asked (`excludes`). HEMY_EXCLUDES=stay: both ways
        (a question also blocks every template that lists it) and over everything the stay was asked in any
        session (`asked`), so a second try cannot intersect the options of related questions (F13, F5).
        `shown`: templates shown to this stay without an answer and given back (the server's parked questions):
        they block their related templates too, though they may come back themselves.
        session: the evening's rule, one way and within this session only."""
        if setting("HEMY_EXCLUDES", "stay", ("stay", "session")) == "session":
            src = set(session_asked or set())
            return {x for tid in src if tid in self.templates for x in self.templates[tid].excludes}
        src = set(asked) | set(session_asked or set()) | set(shown or set())
        out = {x for tid in src if tid in self.templates for x in self.templates[tid].excludes}
        out |= {t.id for t in self.templates.values() if src & set(t.excludes)}
        return out

    def eligible_candidates(self, stay: dict, logs: dict, asked: set[str], remarks: list[str] | set[str],
                            ctx: Ctx, session_asked: set[str] | None = None,
                            withhold: set[str] | frozenset[str] | None = None,
                            shown: set[str] | None = None) -> list[Candidate]:
        """Eligible unused templates with their expected information, most informative first. `withhold`:
        templates the caller does not allow at this point (the engine's schedule rule). `shown`: see blocked_by."""
        skip = {r.split(":", 1)[1] for r in remarks if isinstance(r, str) and r.startswith("skip_family:")}
        blocked = self.blocked_by(set(asked), session_asked, shown) | set(withhold or ())
        own = setting("HEMY_RANK", RANK_DEFAULT, ("average", "own")) == "own"
        out = []
        for t in self.templates.values():
            if not t.ask or t.id in asked or t.id in blocked or t.family in skip:
                continue
            truths = self.applies(t, stay, logs, ctx)
            if not truths:
                continue
            k = min(t.options, len(universe(t, ctx, truths)))
            if k < 2:
                continue
            if own:   # the default: information for this guest's own true answer (F10: helps a guesser)
                pop = self.population(t, stay, ctx)
                infos = [expected_info(t.p_guest, p_stranger(v, pop, k, universe_size(t, ctx), t.p_stranger_min))
                         for v in truths]
                info = sum(infos) / len(infos)
            else:     # the same value for every stay tonight: the order of the questions says nothing of the answer
                info = self.average_info(t, ctx)
            if info < self.min_info:
                continue
            out.append(Candidate(t, truths, round(info, 3), k))
        out.sort(key=lambda c: -c.info_bits)
        if setting("HEMY_BREAKFAST", "last", ("last", "normal")) == "last" and any(
                c.template.id not in RANK_LAST for c in out):
            out = [c for c in out if c.template.id not in RANK_LAST]
        return out

    def average_info(self, t: Template, ctx: Ctx) -> float:
        """The template's expected information averaged over tonight's comparable stays (every in-house stay it
        applies to), each computed exactly as for that stay's own answer (its population leaves it out).
        The same number for every stay of the hotel tonight: it does not use the guest's own answer (F10)."""
        answers = []
        for s in ctx.hotel.in_house():
            v = self.applies(t, s, ctx.hotel.logs_for(s), ctx)
            if v:
                answers.append(v)
        if not answers:
            return 0.0
        counts: dict[str, int] = {}
        for vs in answers:
            for v in set(vs):
                counts[v] = counts.get(v, 0) + 1
        n, u = len(answers) - 1, universe_size(t, ctx)
        infos = []
        for vs in answers:
            k = min(t.options, len(universe(t, ctx, vs)))
            if k < 2:
                continue
            per = []
            for v in vs:
                share = (counts[v] - 1 + ALPHA / max(u, 1)) / (n + ALPHA)
                ps = min(P_STRANGER_MAX, max(1.0 / k, share, t.p_stranger_min))
                per.append(expected_info(t.p_guest, ps))
            infos.append(sum(per) / len(per))
        return sum(infos) / len(infos) if infos else 0.0

    # ---------------------------------------------------------------- remarks ("I did not use ...", F6)
    def family_use(self, fam: str, stay: dict, logs: dict) -> bool | None:
        """Does the record show that this stay used the family? None: a remark cannot be checked for it."""
        if fam == "minibar":                 # minibar facts count for rooms with one registered guest only
            return is_solo(stay) and bool(logs["minibar"])
        if fam in OUTLETS:
            return any(r.get("outlet") == fam and r.get("items") for r in logs["pos"])
        if fam == "charges":
            return any(r.get("items") for r in logs["pos"])
        if fam == "requests":
            return bool(logs["requests"])
        if fam == "hemy":
            return bool(logs["hemy_checkin"])
        if fam == "booking":                 # "my employer booked it": the record says who booked
            by = stay.get("booked_by")
            return None if by in (None, "") else by == "guest"
        return None

    def remark_weight(self, fam: str, stay: dict, ctx: Ctx) -> tuple[float, float]:
        """The weight of a wrong answer to "did you use <family>?" (two options; the true one is "yes"):
        log2((1 - p_guest) / (1 - p_stranger)), p_stranger = max(1/2, share of comparable in-house stays that
        used it), smoothed like every other share. Returns (weight <= 0, p_stranger)."""
        sid = stay.get("stay_id")
        uses = []
        for s in ctx.hotel.in_house():
            if s.get("stay_id") == sid or (fam == "minibar" and not is_solo(s)):
                continue
            u = self.family_use(fam, s, ctx.hotel.logs_for(s))
            if u is not None:
                uses.append(u)
        share = (sum(uses) + ALPHA / 2) / (len(uses) + ALPHA)
        ps = min(P_STRANGER_MAX, max(0.5, share))
        return min(0.0, math.log2((1 - REMARK_P_GUEST) / (1 - ps))), ps

    def eligible(self, stay: dict, logs: dict, asked, remarks, ctx: Ctx | None = None) -> list[Template]:
        """Contract signature: eligible(stay, logs, asked, remarks) -> list[Template]."""
        ctx = ctx or _default_ctx()
        return [c.template for c in self.eligible_candidates(stay, logs, set(asked), list(remarks), ctx)]

    # ---------------------------------------------------------------- options
    def build_options(self, t: Template, stay: dict | None, logs: dict | None, rng: random.Random, ctx: Ctx,
                      fake: bool = False) -> dict | None:
        """Options for one question. Returns {"options": [{"id", "value"}], "true_ids": [...],
        "true_value", "k", "p_stranger", "w_right", "w_wrong"} or None if no clean option set exists.
        fake=True (unknown room): the 'truth' is drawn from the same distribution as real truths."""
        pop = self.population(t, stay, ctx)
        if fake:
            pool = [v for vs in pop for v in vs] or universe(t, ctx, [])
            if not pool:
                return None
            truths = [rng.choice(pool)]
        else:
            truths = self.applies(t, stay or {}, logs or {}, ctx)
            if not truths:
                return None
        shown = rng.choice(truths)
        uni = universe(t, ctx, [shown])
        k = min(t.options, len(uni))
        counts: dict[str, int] = {}
        for vs in pop:
            for v in set(vs):
                counts[v] = counts.get(v, 0) + 1
        if t.layout == "shuffle" or shown not in uni:
            cands = [v for v in uni if v not in truths]
            decoys = _weighted_sample(cands, [counts.get(v, 0) + 1 for v in cands], k - 1, rng)
            values_shown = decoys + [shown]
            rng.shuffle(values_shown)
        else:  # ordered / around: consecutive values, the true one at a uniformly random position
            i = uni.index(shown)
            if len(uni) <= k:
                values_shown = list(uni)
            else:
                lo_min, lo_max = max(0, i - k + 1), min(i, len(uni) - k)
                lo = rng.randint(lo_min, lo_max)
                values_shown = uni[lo:lo + k]
        # banned-content check on every label we would show (all languages)
        clean = [v for v in values_shown if not any(banned_terms_in(value_label(v, lg)) for lg in LANGS)]
        if shown not in clean or len(clean) < 2:
            return None
        values_shown = clean
        ids = [chr(ord("a") + j) for j in range(len(values_shown))]
        options = [{"id": i_, "value": v} for i_, v in zip(ids, values_shown)]
        true_set = {shown} if fake else set(truths)
        true_ids = [o["id"] for o in options if o["value"] in true_set]
        k = len(options)
        ps = p_stranger(shown, pop, k, universe_size(t, ctx), t.p_stranger_min)
        wr, ww = weights(t.p_guest, ps)
        return {"options": options, "true_ids": true_ids, "true_value": shown, "k": k,
                "p_stranger": ps, "w_right": wr, "w_wrong": ww}

    # ---------------------------------------------------------------- weight (contract signature)
    def weight(self, t: Template, stay: dict, logs: dict, answer_correct: bool | None,
               ctx: Ctx | None = None, true_value: str | None = None) -> float:
        """Weight in bits of one answer: right, wrong, or None = "I don't know" (0)."""
        if answer_correct is None:
            return 0.0
        ctx = ctx or _default_ctx()
        truths = self.applies(t, stay, logs, ctx)
        if not truths:
            return 0.0
        v = true_value if true_value in truths else truths[0]
        pop = self.population(t, stay, ctx)
        k = min(t.options, len(universe(t, ctx, [v])))
        wr, ww = weights(t.p_guest, p_stranger(v, pop, k, universe_size(t, ctx), t.p_stranger_min))
        return wr if answer_correct else ww


# ====================================================================== maths
def p_stranger(value: str, population: list[list[str]], k: int, u: int, floor: float = 0.0) -> float:
    """max(1/k, smoothed share of comparable stays with this answer, the template's public floor), <= 0.99."""
    n = len(population)
    c = sum(1 for vs in population if value in vs)
    share = (c + ALPHA / max(u, 1)) / (n + ALPHA)
    return min(P_STRANGER_MAX, max(1.0 / max(k, 1), share, floor))


def weights(p_guest: float, p_str: float) -> tuple[float, float]:
    right = min(WEIGHT_CAP, max(0.0, math.log2(p_guest / p_str)))
    wrong = min(0.0, math.log2((1 - p_guest) / (1 - p_str)))
    return right, wrong


def expected_info(p_guest: float, p_str: float) -> float:
    r, w = weights(p_guest, p_str)
    return p_guest * r + (1 - p_guest) * w


def _weighted_sample(items: list, w: list[float], n: int, rng: random.Random) -> list:
    items, w = list(items), list(w)
    out = []
    while items and len(out) < n:
        x = rng.random() * sum(w)
        acc = 0.0
        for j, wj in enumerate(w):
            acc += wj
            if x <= acc:
                break
        out.append(items.pop(j))
        w.pop(j)
    return out


# ====================================================================== reading the true answers
def is_solo(stay: dict) -> bool:
    if "solo" in stay and stay["solo"] is not None:
        return bool(stay["solo"])
    return int(stay.get("adults", 1)) + int(stay.get("children", 0)) == 1


def _uniq(xs) -> list[str]:
    seen, out = set(), []
    for x in xs:
        if x and x not in seen:
            seen.add(x)
            out.append(x)
    return out


def _window(dt: datetime, bounds=(18, 20, 22)) -> str:
    h = dt.hour + dt.minute / 60
    if h < 6:            # after midnight counts as late evening
        return "after 22:00" if bounds == (18, 20, 22) else "after 21:00"
    a, b, c = bounds
    if bounds == (18, 20, 22):
        return TIME_WINDOWS[0] if h < a else TIME_WINDOWS[1] if h < b else TIME_WINDOWS[2] if h < c else TIME_WINDOWS[3]
    labels = ["before 15:00", "15:00–18:00", "18:00–21:00", "after 21:00"]
    return labels[0] if h < a else labels[1] if h < b else labels[2] if h < c else labels[3]


_TIME_RE = re.compile(r"(\d{1,2})\s*[:.h]\s*(\d{2})")


def parse_time(detail: str | None) -> str | None:
    m = _TIME_RE.search(detail or "")
    if not m:
        m2 = re.search(r"\b(\d{1,2})\s*(?:uhr|h|o'?clock)\b", fold(detail or ""))
        if not m2:
            return None
        hh, mm = int(m2.group(1)), 0
    else:
        hh, mm = int(m.group(1)), int(m.group(2))
    if not (0 <= hh <= 23 and 0 <= mm <= 59):
        return None
    return f"{hh:02d}:{mm:02d}"


def parse_destination(detail: str | None) -> str | None:
    d = fold(detail or "")
    if not d:
        return None
    if "badisch" in d:
        return "dest:badischer"
    if any(w in d for w in ("airport", "flughafen", "aeroport", "aeroporto", "euroairport", "bsl", "mulhouse")):
        return "dest:airport"
    if any(w in d for w in ("messe", "fair", "exhibition", "foire", "fiera", "congress", "kongress")):
        return "dest:messe"
    if any(w in d for w in ("sbb", "station", "bahnhof", "gare", "stazione", "train", "railway")):
        return "dest:station"
    if any(w in d for w in ("centre", "center", "zentrum", "innenstadt", "city", "altstadt", "old town", "marktplatz", "centro")):
        return "dest:city_centre"
    return None


def values(t: Template, stay: dict, logs: dict, ctx: Ctx) -> list[str]:
    """The true answer(s) of template t for this stay (canonical option values)."""
    k = t.kind
    cat = ctx.catalog
    if k == "minibar_item":
        return _uniq(r.get("item") for r in logs["minibar"] if r.get("item") in cat.get("minibar", []))
    if k == "minibar_drink":
        return _uniq(r.get("item") for r in logs["minibar"] if r.get("item") in DRINKS)
    if k == "minibar_snack":
        return _uniq(r.get("item") for r in logs["minibar"]
                     if r.get("item") in cat.get("minibar", []) and r.get("item") not in DRINKS)
    if k == "minibar_category":
        items = {r.get("item") for r in logs["minibar"]}
        d, s = bool(items & DRINKS), bool(items - DRINKS)
        return ["mb:both" if d and s else "mb:drinks" if d else "mb:snacks" if s else "mb:nothing"]
    if k in ("bar_items", "restaurant_items", "room_service_items"):
        outlet = k[: -len("_items")]
        menu = set(cat.get(outlet, []))
        return _uniq(i for r in logs["pos"] if r.get("outlet") == outlet for i in (r.get("items") or []) if i in menu)
    if k in ("bar_time", "room_service_time"):
        outlet = "bar" if k == "bar_time" else "room_service"
        lines = [r for r in logs["pos"] if r.get("outlet") == outlet and r.get("items")]
        return [_window(parse_ts(lines[-1]["ts"]))] if lines else []
    if k == "bar_count":
        lines = [r for r in logs["pos"] if r.get("outlet") == "bar" and r.get("items")]
        if not lines:
            return []
        n = len(lines[-1]["items"])
        return [f"n:{n}" if n < 4 else "n:4+"]
    if k == "restaurant_meal":
        lines = [r for r in logs["pos"] if r.get("outlet") == "restaurant" and r.get("items")]
        if not lines:
            return []
        dt = parse_ts(lines[-1]["ts"])
        rel = (ctx.night - dt.date()).days if dt.hour >= 12 else (ctx.night - dt.date()).days
        rel = min(max(rel, 0), 2)
        meal = "lunch" if 10 <= dt.hour < 16 else "dinner"
        return [f"meal:{meal}|{rel}"]
    if k == "charges":
        used = [o for o in OUTLETS if any(r.get("outlet") == o and r.get("items") for r in logs["pos"])]
        return ["ch:" + "+".join(used)] if used else ["ch:none"]
    if k == "request_kinds":
        return _uniq(r.get("kind") for r in logs["requests"] if r.get("kind") in cat.get("request_kinds", []))
    if k.startswith("time:"):
        kind = k.split(":", 1)[1]
        return _uniq(parse_time(r.get("detail")) for r in logs["requests"] if r.get("kind") == kind)
    if k == "taxi_destination":
        return _uniq(parse_destination(r.get("detail")) for r in logs["requests"] if r.get("kind") == "taxi")
    if k == "hemy_topics":
        return _uniq(r.get("topic") for r in logs["hemy_checkin"] if r.get("topic") in cat.get("hemy_topics", []))
    if k.startswith("field:"):
        name = k.split(":", 1)[1]
        v = stay.get(name)
        allowed = {"price_band": "price_bands", "channel": "channels", "card_type": "card_types",
                   "arrival_window": "arrival_windows"}.get(name)
        if v in (None, "") or (allowed and v not in cat.get(allowed, [])):
            return []
        return [str(v)]
    if k == "breakfast":
        v = stay.get("breakfast")
        return [] if v is None else ["bf:yes" if v else "bf:no"]
    if k == "special_requests":
        allowed = set(cat.get("special_requests", []))
        return _uniq(x for x in (stay.get("special_requests") or []) if x in allowed)
    if k == "checkin_window":
        dt = parse_ts(stay.get("checked_in_at"))
        return [_window(dt, (15, 18, 21))] if dt else []
    if k == "checkout_day":
        dep = stay.get("departure")
        if not dep:
            return []
        if setting("HEMY_LONG_STAY_CHECKOUT", "skip", ("skip", "replace")) == "skip":
            # F12: a departure outside the days shown would have to replace one of them and stand out
            first = ctx.night + timedelta(days=1)
            try:
                d = date.fromisoformat(str(dep)[:10])
            except ValueError:
                return []
            if not (first <= d < first + timedelta(days=t.options)):
                return []
        return [f"date:{dep}"]
    if k == "party":
        a, c = int(stay.get("adults") or 1), int(stay.get("children") or 0)
        return [f"party:{min(a, 2)}|{min(c, 2)}"]
    if k in ("room_view", "room_beds", "room_tv"):
        info = config.room_info(str(stay.get("room") or ""))
        if not info:
            return []
        return [f"view:{info['view']}"] if k == "room_view" else [f"beds:{info['beds']}"] if k == "room_beds" else ["yes" if info["tv"] else "no"]
    return []


def universe(t: Template, ctx: Ctx, truths: list[str]) -> list[str]:
    """All values an option of t can take (decoys come from here), in natural order where it has one."""
    k = t.kind
    cat = ctx.catalog
    if k == "minibar_item":
        return list(cat.get("minibar", []))
    if k == "minibar_drink":
        return [x for x in cat.get("minibar", []) if x in DRINKS]
    if k == "minibar_snack":
        return [x for x in cat.get("minibar", []) if x not in DRINKS]
    if k == "minibar_category":
        return list(MINIBAR_CATS)
    if k in ("bar_items", "restaurant_items", "room_service_items"):
        return list(cat.get(k[: -len("_items")], []))
    if k in ("bar_time", "room_service_time"):
        return list(TIME_WINDOWS)
    if k == "bar_count":
        return ["n:1", "n:2", "n:3", "n:4+"]
    if k == "restaurant_meal":
        return list(MEALS)
    if k == "charges":
        return list(CHARGE_COMBOS)
    if k == "request_kinds":
        return list(cat.get("request_kinds", []))
    if k.startswith("time:"):
        if not truths:
            return []
        h, m = (int(x) for x in truths[0].split(":"))
        base = h * 60 + m
        step = t.step_min
        lo = base - step * (t.options - 1)
        hi = base + step * (t.options - 1)
        lo, hi = max(lo, 0), min(hi, 23 * 60 + 59)
        return [f"{x // 60:02d}:{x % 60:02d}" for x in range(base - ((base - lo) // step) * step, hi + 1, step)]
    if k == "taxi_destination":
        return list(DESTS)
    if k == "hemy_topics":
        return list(cat.get("hemy_topics", []))
    if k.startswith("field:"):
        name = k.split(":", 1)[1]
        return list(cat.get({"price_band": "price_bands", "channel": "channels", "card_type": "card_types",
                             "arrival_window": "arrival_windows"}[name], []))
    if k == "breakfast":
        return ["bf:yes", "bf:no"]
    if k == "special_requests":
        return list(cat.get("special_requests", []))
    if k == "checkin_window":
        return list(cat.get("arrival_windows", []))
    if k == "checkout_day":
        first = ctx.night + timedelta(days=1)
        days = [first + timedelta(days=j) for j in range(t.options)]
        vals = [f"date:{d.isoformat()}" for d in days]
        for tv in truths:   # a long stay: its departure replaces the last day
            if tv not in vals and tv.startswith("date:"):
                vals[-1] = tv
        return vals
    if k == "party":
        return list(PARTIES)
    if k == "room_view":
        return list(VIEWS)
    if k == "room_beds":
        return list(BEDS)
    if k == "room_tv":
        return ["yes", "no"]
    return []


def universe_size(t: Template, ctx: Ctx) -> int:
    """U for smoothing: the number of answers a guest could plausibly have."""
    if t.kind.startswith("time:"):
        return 16
    if t.kind == "checkout_day":
        return 5
    return max(2, len(universe(t, ctx, [])) or 2)


def _default_ctx() -> Ctx:
    from .store import HotelData
    s = config.Settings.from_env()
    return Ctx(HotelData(s.data_dir), config.HotelClock(s.clock_offset_min or 0).now())


# module-level helpers with the contract's signatures (default bank)
_BANK: QuestionBank | None = None


def bank() -> QuestionBank:
    global _BANK
    if _BANK is None:
        _BANK = QuestionBank()
    return _BANK


def eligible(stay, logs, asked, remarks, ctx: Ctx | None = None):
    return bank().eligible(stay, logs, asked, remarks, ctx)


def build_options(template, stay, logs, rng, ctx: Ctx | None = None):
    """Contract signature: -> (options, true_ids)."""
    r = bank().build_options(template, stay, logs, rng, ctx or _default_ctx())
    return (r["options"], r["true_ids"]) if r else ([], [])


def weight(template, stay, logs, answer_correct, ctx: Ctx | None = None) -> float:
    return bank().weight(template, stay, logs, answer_correct, ctx)
