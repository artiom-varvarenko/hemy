#!/usr/bin/env python3
"""Worked weights (report section 4, "Evidence from answers") and evidence capacity per stay on synthetic hotels.

    cd hemy && PYTHONDONTWRITEBYTECODE=1 .venv/bin/python docs/report/worked_weights.py --seeds 7 1 2 3 4

Read-only use of src/: generates each hotel with src/tools/gen_hotel.py (class Gen, 40 rooms, the given 'now'
in Europe/Zurich) into a temporary folder (or --out), then uses src/hemy/questions.py exactly as the engine does:
eligible_candidates() for every in-house stay, p_stranger() and weights() for the true answer.
"Capacity" = the score reached if the guest answers the six questions with the largest right-weight correctly
(respecting 'excludes'); it is an upper bound of what a session can reach, not a simulation.
The last line gives the largest weight of a right answer over all eligible questions of all stays, and how many
right answers the two bars need at least at that weight (the report quotes it: 2.20 bits, four and five).
Nothing in src/ or src/hotel/ is written; without --out the generated hotels are deleted at the end.
"""
from __future__ import annotations

import argparse
import math
import shutil
import sys
import tempfile
from datetime import datetime
from pathlib import Path

SRC = Path(__file__).resolve().parents[2] / "src"
sys.path.insert(0, str(SRC))
sys.path.insert(0, str(SRC / "tools"))

from hemy.config import FULL_AT, LIMITED_AT, TZ  # noqa: E402
from hemy.questions import Ctx, QuestionBank, p_stranger, universe_size, weights  # noqa: E402
from hemy.store import HotelData  # noqa: E402
import gen_hotel  # noqa: E402

EXAMPLES = ["minibar_snack", "wakeup_time", "bar_item", "hemy_topic", "channel", "checkout_day", "breakfast"]


def build(seed: int, now: datetime, out: Path) -> HotelData:
    out.mkdir(parents=True, exist_ok=True)
    for f in ("catalog.yaml", "info.yaml"):
        shutil.copy(SRC / "hotel" / f, out / f)
    g = gen_hotel.Gen(seed, 40, now)
    g.run()
    g.write(out)
    return HotelData(out)


def capacity(bank: QuestionBank, cands: list[tuple], skip_families: tuple = ()) -> float:
    total, used, blocked = 0.0, 0, set()
    for tid, fam, _v, _k, _ps, wr, _ww in sorted(cands, key=lambda x: -x[5]):
        if fam in skip_families or tid in blocked or used >= 6:
            continue
        used += 1
        blocked |= set(bank.get(tid).excludes)
        total += wr
    return total


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, nargs="+", default=[7, 1, 2, 3, 4])
    ap.add_argument("--now", default="2026-12-03T23:30", help="hotel clock, Europe/Zurich")
    ap.add_argument("--out", default=None, help="folder for the generated hotels (default: a temporary folder)")
    a = ap.parse_args()
    now = datetime.fromisoformat(a.now).replace(tzinfo=TZ)
    root = Path(a.out) if a.out else Path(tempfile.mkdtemp(prefix="hemy-weights-"))
    bank = QuestionBank()
    tot = {"stays": 0, "full": 0, "limited": 0, "full_actions": 0, "limited_actions": 0, "room_candidates": 0}
    best = (0.0, "", 0)   # largest weight of a right answer: (bits, template id, seed)
    for i, seed in enumerate(a.seeds):
        hotel = build(seed, now, root / f"seed{seed}")
        ctx = Ctx(hotel, now)
        stays = hotel.in_house()
        n_elig = []
        for s in stays:
            logs = hotel.logs_for(s)
            cands = []
            for c in bank.eligible_candidates(s, logs, set(), [], ctx):
                v = c.truths[0]
                pop = bank.population(c.template, s, ctx)
                ps = p_stranger(v, pop, c.k, universe_size(c.template, ctx), c.template.p_stranger_min)
                wr, ww = weights(c.template.p_guest, ps)
                cands.append((c.template.id, c.template.family, v, c.k, ps, wr, ww))
            n_elig.append(len(cands))
            for c in cands:
                if c[5] > best[0]:
                    best = (c[5], c[0], seed)
            tot["room_candidates"] += sum(1 for c in cands if c[1] == "room")
            cap = capacity(bank, cands)
            cap_act = capacity(bank, cands, ("booking", "room"))
            tot["stays"] += 1
            tot["full"] += cap >= FULL_AT
            tot["limited"] += cap >= LIMITED_AT
            tot["full_actions"] += cap_act >= FULL_AT
            tot["limited_actions"] += cap_act >= LIMITED_AT
            if i == 0:   # worked examples from the first seed: the first stay where each example applies
                for tid, fam, v, k, ps, wr, ww in cands:
                    if tid in EXAMPLES:
                        EXAMPLES.remove(tid)
                        print(f"seed {seed} {tid:15s} ({fam}) truth={v} k={k} p_guest={bank.get(tid).p_guest:.2f} "
                              f"p_stranger={ps:.3f} right=+{wr:.2f} wrong={ww:.2f}")
        if i == 0:
            for s in stays:   # a solo guest who took nothing from the minibar
                if s.get("solo") and not hotel.logs_for(s)["minibar"]:
                    t = bank.get("minibar_any")
                    ps = p_stranger("mb:nothing", bank.population(t, s, ctx), 4, universe_size(t, ctx))
                    wr, ww = weights(t.p_guest, ps)
                    info = t.p_guest * wr + (1 - t.p_guest) * ww
                    print(f"seed {seed} minibar_any 'nothing' p_stranger={ps:.3f} right=+{wr:.2f} wrong={ww:.2f} "
                          f"expected={info:.3f} bits (asked only if >= {bank.min_info})")
                    break
            t = bank.get("room_tv")
            wr, ww = weights(t.p_guest, t.p_stranger_min)
            print(f"seed {seed} room_tv 'yes' p_stranger={t.p_stranger_min:.2f} right=+{wr:.2f} wrong={ww:.2f}")
        n_elig.sort()
        print(f"seed {seed}: {len(stays)} in-house stays; eligible templates per stay min {n_elig[0]}, "
              f"median {n_elig[len(n_elig) // 2]}, max {n_elig[-1]}")
    print(f"all seeds: {tot['stays']} stays; capacity with six right answers reaches FULL for {tot['full']}, "
          f"LIMITED for {tot['limited']}; without booking facts FULL for {tot['full_actions']}, "
          f"LIMITED for {tot['limited_actions']} (room facts eligible in {tot['room_candidates']} cases: "
          f"their floors keep them below the 0.15-bit filter)")
    if best[0] > 0:
        print(f"largest weight of a right answer: +{best[0]:.2f} bits ({best[1]}, seed {best[2]}); at that weight "
              f"LIMITED ({LIMITED_AT:.2f} bits) needs at least {math.ceil(LIMITED_AT / best[0])} right answers and "
              f"FULL ({FULL_AT:.2f} bits) at least {math.ceil(FULL_AT / best[0])}")
    if a.out:
        print(f"hotels written to {root}")
    else:
        shutil.rmtree(root, ignore_errors=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
