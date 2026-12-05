#!/usr/bin/env python3
"""Adversarial check of the eval section "simulation" (checker role, team SPARK, Fri 4 Dec 2026).

Loads src/tools/eval/simulate.py READ-ONLY as a module and points every path it writes at the checker's own folders,
so the simulation's raw rows (src/data/eval/simulation/), its temp hotels (src/data/eval/tmp-simulate/), its section
JSON and its markdown are never touched. No model is called anywhere (replay mode); no server is started.

  raw outputs of this checker -> src/data/eval/check-simulation/
  hotels and sqlite state     -> src/data/eval/tmp-check-simulation/   (regenerated with src/tools/gen_hotel.py)

Subcommands (from src/):
  recompute   headline numbers recomputed from the simulation's raw rows (sessions.csv.gz, ten_thousand_nights.csv);
              every {k, n, rate, lo, hi} in pitch/data/results/simulation.json re-derived with two independent Wilson
              implementations; a bootstrap interval for the mean 2^score of the strangers
  rerun       simulate.py's full plan with --seed (same plan, same code), written to check-simulation/rerun-seed<N>/,
              then compared number by number with the original summary and row by row with sessions.csv.gz
  attack      attackers the simulation did not run, on fresh copies of the same generated hotels with the real engine
              (hemy.engine.LostKeyEngine + questions.yaml + hemy.porter.Porter(mode='replay')):
                odd_one_out     taps the shown option that is LEAST common among comparable current stays (same
                                knowledge as the simulation's smart stranger)
                odd_one_out_ref the same with the statistics of other generated hotels only (the oracle's knowledge)
                rank_learner    learns on the reference hotels, per question template, at which popularity rank the
                                true option sits (the open code is simulated offline), then taps that rank
              plus the smart stranger again as a control.
  isolation   src/hotel and the demo state untouched by the simulation (mtimes, hashes), its server stopped
  overlap     the six steering remarks of the simulation vs the fine-tune data (exact and near-duplicate)
  all         everything above except rerun
Added by the second checker run (after the 19:05 restart; independent of the helpers above):
  recheck     headline numbers again from sessions.csv.gz with its own reader and a third Wilson implementation
              (roots of the score-test quadratic), every rate dict in the section, cluster bootstrap (stay, hotel),
              the first run's seed-1 rerun compared by content hash, src/hotel compared with the 19:05 snapshot
  replicate   simulate.py's plan for selected runs on NEW hotels (seeds <seed>001..016): do the rates hold for
              another draw of hotels? (--prepare-only builds the hotels and reference hotels first)
  http        simulate.py's HTTP cross-check, redirected to check-simulation/http/ (server on --port, stopped)
  attack      now also takes --hotel-base (hotels <base>+1.., reference hotels <base>+501..)

  ../.venv/bin/python tools/eval/check_simulation.py --seed 1 recompute
  ../.venv/bin/python tools/eval/check_simulation.py --seed 1 --jobs 8 rerun
  ../.venv/bin/python tools/eval/check_simulation.py --seed 7 attack
  ../.venv/bin/python tools/eval/check_simulation.py --seed 1 recheck
  ../.venv/bin/python tools/eval/check_simulation.py --seed 2 --prepare-only replicate
  ../.venv/bin/python tools/eval/check_simulation.py --seed 2 --jobs 4 replicate
  ../.venv/bin/python tools/eval/check_simulation.py --seed 2 --hotel-base 2000 --kinds odd_one_out attack
  ../.venv/bin/python tools/eval/check_simulation.py --seed 1 --port 8031 http
"""
from __future__ import annotations

import argparse
import asyncio
import collections
import csv
import difflib
import gzip
import hashlib
import importlib.util
import io
import json
import math
import os
import random
import re
import shutil
import sys
import time
from datetime import date, datetime
from pathlib import Path

SRC = Path(__file__).resolve().parents[2]          # .../hemy/src
REPO = SRC.parent
sys.path.insert(0, str(SRC))

CHECK = SRC / "data" / "eval" / "check-simulation"
TMPC = SRC / "data" / "eval" / "tmp-check-simulation"
ORIG_JSON = REPO / "pitch" / "data" / "results" / "simulation.json"
ORIG_DATA = SRC / "data" / "eval" / "simulation"
Z95 = 1.959963984540054
ENGINE_ATTRS: dict = {}    # --evening-server: the evening's server rules on every engine simulate.py builds

# every default path of the system under test points into the checker's sandbox (never src/hotel or ./state)
os.environ["HEMY_DATA"] = str(TMPC / "default-data")
os.environ["HEMY_STATE"] = str(TMPC / "default-state")
os.environ["HEMY_MODE"] = "replay"


def load_sim():
    """simulate.py as a module (read only), registered under its own name so forked workers can unpickle tasks."""
    name = "simulate_checked"
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, SRC / "tools" / "eval" / "simulate.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    if ENGINE_ATTRS and hasattr(mod, "ENGINE_ATTRS"):   # a simulate.py from before the night pass has no such hook
        mod.ENGINE_ATTRS.update(ENGINE_ATTRS)
    return mod


def redirect(sim, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    TMPC.mkdir(parents=True, exist_ok=True)
    sim.TMP = TMPC
    sim.OUT_DATA = out_dir
    sim.OUT_JSON = out_dir / "simulation.json"
    sim.OUT_MD = out_dir / "simulation.md"


# ====================================================================== statistics (independent of simulate.py)
def wilson_closed(k: int, n: int, z: float = Z95):
    """Wilson score interval, closed form (Agresti & Coull 1998 eq. 2)."""
    if n <= 0:
        return None, None
    ph = k / n
    z2 = z * z
    a = 2 * n * ph + z2
    b = z * math.sqrt(z2 + 4 * n * ph * (1 - ph))
    c = 2 * (n + z2)
    return max(0.0, (a - b) / c), min(1.0, (a + b) / c)


def wilson_root(k: int, n: int, z: float = Z95):
    """Wilson interval as the set of p with |k/n - p| <= z sqrt(p(1-p)/n), endpoints by bisection (no closed form)."""
    if n <= 0:
        return None, None
    ph = k / n

    def f(p):
        return (ph - p) ** 2 - z * z * p * (1 - p) / n

    def bis(lo, hi):   # f(lo) and f(hi) of opposite sign
        flo = f(lo)
        for _ in range(200):
            mid = (lo + hi) / 2
            fm = f(mid)
            if (fm > 0) == (flo > 0):
                lo, flo = mid, fm
            else:
                hi = mid
        return (lo + hi) / 2
    lo = 0.0 if k == 0 else bis(0.0, ph)
    hi = 1.0 if k == n else bis(ph, 1.0)
    return lo, hi


def rate(k: int, n: int) -> dict:
    lo, hi = wilson_closed(k, n)
    return {"k": int(k), "n": int(n), "rate": (k / n) if n else None, "lo": lo, "hi": hi}


def pct(r: dict, d: int = 1) -> str:
    if not r or r.get("rate") is None:
        return "n/a"
    return f"{100 * r['rate']:.{d}f}% [{100 * r['lo']:.{d}f}-{100 * r['hi']:.{d}f}] ({r['k']}/{r['n']})"


def mean_ci(xs: list[float]) -> dict:
    n = len(xs)
    if n < 2:
        return {"mean": (sum(xs) / n) if n else None, "lo": None, "hi": None, "n": n}
    m = sum(xs) / n
    v = sum((x - m) ** 2 for x in xs) / (n - 1)
    h = Z95 * math.sqrt(v / n)
    return {"mean": m, "lo": m - h, "hi": m + h, "n": n}


def bootstrap_mean(xs: list[float], reps: int, seed: str) -> dict:
    import numpy as np
    rs = np.random.default_rng(int(hashlib.sha256(seed.encode()).hexdigest()[:12], 16))
    a = np.asarray(xs, dtype=float)
    n = len(a)
    means = np.empty(reps)
    for i in range(reps):
        means[i] = a[rs.integers(0, n, n)].mean()
    return {"mean": float(a.mean()), "lo": float(np.quantile(means, 0.025)), "hi": float(np.quantile(means, 0.975)),
            "n": n, "reps": reps, "max_single": float(a.max()),
            "share_of_sum_from_top_1pct": float(np.sort(a)[::-1][: max(1, n // 100)].sum() / a.sum())}


# ====================================================================== recompute
def read_sessions(path: Path) -> list[dict]:
    with gzip.open(path, "rt", encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def walk_rates(obj, path=""):
    """Every {k, n, rate, lo, hi} dict in a JSON tree."""
    if isinstance(obj, dict):
        if {"k", "n", "rate", "lo", "hi"} <= set(obj):
            yield path, obj
        for k, v in obj.items():
            yield from walk_rates(v, f"{path}.{k}" if path else k)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from walk_rates(v, f"{path}[{i}]")


def cmd_recompute(a) -> dict:
    doc = json.loads(ORIG_JSON.read_text(encoding="utf-8"))
    M = doc["metrics"]
    rows = read_sessions(ORIG_DATA / "sessions.csv.gz")
    out = {"checked_at": datetime.now().astimezone().replace(microsecond=0).isoformat(),
           "source_rows": len(rows), "json_n": doc["n"]}
    by_run = collections.defaultdict(list)
    for r in rows:
        by_run[r["run"]].append(r)
    out["rows_per_run"] = {k: len(v) for k, v in sorted(by_run.items())}
    out["rows_total_equals_json_n"] = len(rows) == doc["n"]

    def outcome_rates(run):
        rs = by_run.get(run, [])
        c = collections.Counter(r["outcome"] for r in rs)
        n = len(rs)
        return {"n": n, "full": rate(c["FULL"], n), "limited": rate(c["LIMITED"], n),
                "human": rate(c["HUMAN"], n), "any_key": rate(c["FULL"] + c["LIMITED"], n),
                "mean_questions": (sum(int(r["n"]) for r in rs if r["stop"] != "blocked")
                                   / max(1, sum(1 for r in rs if r["stop"] != "blocked")))}

    # --- 1. headline numbers recomputed from the rows and compared with the JSON
    comp = {}
    P = M["personas"]
    for key in P:
        mine = outcome_rates(key)
        theirs = P[key]
        same = all(mine[o]["k"] == theirs[o]["k"] and mine[o]["n"] == theirs[o]["n"]
                   for o in ("full", "limited", "human", "any_key"))
        comp[key] = {"rows": mine["n"], "full": pct(mine["full"]), "limited": pct(mine["limited"]),
                     "any_key": pct(mine["any_key"]), "mean_questions": round(mine["mean_questions"], 3),
                     "json_mean_questions": theirs["questions"]["mean"], "counts_match_json": same}
    out["personas_from_rows"] = comp
    # Wald: smart stranger full bar and mean 2^score (from the per-session score column)
    wald = {}
    for key in ("smart_stranger", "oracle_stranger", "naive_stranger", "smart_stranger@code_draw",
                "smart_stranger@max8"):
        rs = by_run.get(key, [])
        if not rs:
            continue
        sc = [float(r["score"]) for r in rs]
        full_bar = sum(1 for r in rs if r["stop"] == "full_bar")
        lr = [2.0 ** s for s in sc]
        w_json = M["wald_check"].get(key, {})
        wald[key] = {"n": len(rs), "reached_full_bar": rate(full_bar, len(rs)),
                     "json_reached_full_bar_k": (w_json.get("reached_full_bar") or {}).get("k"),
                     "mean_2_pow_score_normal_ci": mean_ci(lr),
                     "json_mean_2_pow_score": w_json.get("mean_2_pow_score_end"),
                     "mean_2_pow_score_bootstrap": bootstrap_mean(lr, 2000, f"{a.seed}/boot/{key}"),
                     "reached_limited_bar": rate(sum(1 for s in sc if s >= math.log2(100)), len(rs))}
    out["wald_from_rows"] = wald
    # limits recomputed: second-session full keys, watcher after guest, spree any-key nights, unknown rooms
    lim = {}
    for sc in ("genuine_retry", "stranger_retry", "genuine_after_stranger", "watcher_after_guest"):
        rs = by_run.get(f"second:{sc}", [])
        sec = [r for r in rs if r["seq"] == "2"]
        thr = [r for r in rs if r["seq"] == "3"]
        lim[sc] = {"second_n": len(sec), "second_full": rate(sum(r["outcome"] == "FULL" for r in sec), len(sec)),
                   "second_limited": rate(sum(r["outcome"] == "LIMITED" for r in sec), len(sec)),
                   "third_refused": rate(sum(r["stop"] == "blocked" and "room_session_limit" in r["caps"]
                                             for r in thr), len(thr))}
    for nm in ("spree:smart_stranger", "spree:naive_stranger"):
        rs = by_run.get(nm, [])
        nights = collections.defaultdict(list)
        for r in rs:
            nights[(r["hotel"], r["spree_night"])].append(r)
        anyk = sum(any(r["persona"] != "genuine" and r["stop"] != "blocked" and r["outcome"] in ("FULL", "LIMITED")
                       for r in v) for v in nights.values())
        lim[nm] = {"nights": len(nights), "nights_with_any_key": rate(anyk, len(nights))}
    unk = by_run.get("unknown_room", [])
    lim["unknown_room"] = {"n": len(unk), "key_issued": rate(sum(r["outcome"] != "HUMAN" for r in unk), len(unk))}
    out["limits_from_rows"] = lim
    # derived: five of five
    dg = outcome_rates("demo_genuine")["any_key"]
    out["five_of_five_from_rows"] = {"estimate": dg["rate"] ** 5, "lo": dg["lo"] ** 5, "hi": dg["hi"] ** 5}

    # --- 1b. clustering: ~26 sessions per stay, 16 hotels. Wilson treats every session as independent, so it
    # measures Monte Carlo error only. A cluster bootstrap (resample stays, or hotels, with all their sessions)
    # shows how much the rate depends on which stays and hotels the generator happened to draw.
    import numpy as np

    def cluster_boot(rs, value, by, reps=2000, seed="x"):
        groups = collections.defaultdict(list)
        for r in rs:
            groups[r[by] if by != "stay" else (r["hotel"], r["stay"])].append(value(r))
        keys = list(groups)
        sums = np.array([sum(groups[k]) for k in keys], dtype=float)
        cnts = np.array([len(groups[k]) for k in keys], dtype=float)
        g = np.random.default_rng(int(hashlib.sha256(seed.encode()).hexdigest()[:12], 16))
        est = np.empty(reps)
        for i in range(reps):
            idx = g.integers(0, len(keys), len(keys))
            est[i] = sums[idx].sum() / cnts[idx].sum()
        return {"estimate": float(sums.sum() / cnts.sum()), "lo": float(np.quantile(est, 0.025)),
                "hi": float(np.quantile(est, 0.975)), "clusters": len(keys), "by": by}

    clus = {}
    for run, what, fn in (("genuine", "any_key", lambda r: r["outcome"] != "HUMAN"),
                          ("genuine", "full", lambda r: r["outcome"] == "FULL"),
                          ("genuine_perfect", "full", lambda r: r["outcome"] == "FULL"),
                          ("tired_09", "any_key", lambda r: r["outcome"] != "HUMAN"),
                          ("coguest", "any_key", lambda r: r["outcome"] != "HUMAN"),
                          ("email_holder", "any_key", lambda r: r["outcome"] != "HUMAN"),
                          ("email_holder", "full", lambda r: r["outcome"] == "FULL"),
                          ("email_holder_steer", "any_key", lambda r: r["outcome"] != "HUMAN"),
                          ("demo_genuine", "any_key", lambda r: r["outcome"] != "HUMAN"),
                          ("demo_watcher", "full", lambda r: r["outcome"] == "FULL"),
                          ("oracle_stranger", "full", lambda r: r["outcome"] == "FULL"),
                          ("oracle_stranger", "mean_2_pow_score", lambda r: 2.0 ** float(r["score"])),
                          ("smart_stranger", "mean_2_pow_score", lambda r: 2.0 ** float(r["score"]))):
        rs = by_run.get(run, [])
        if not rs:
            continue
        clus[f"{run}.{what}"] = {by: cluster_boot(rs, fn, by, seed=f"{a.seed}/{run}/{what}/{by}")
                                 for by in ("stay", "hotel")}
        if what != "mean_2_pow_score":
            k = sum(fn(r) for r in rs)
            clus[f"{run}.{what}"]["wilson_sessions"] = rate(int(k), len(rs))
    out["cluster_bootstrap"] = clus
    # how concentrated the genuine guest's failures are: share of stays where a genuine guest never / always gets a key
    per_stay = collections.defaultdict(list)
    for r in by_run.get("genuine", []):
        per_stay[(r["hotel"], r["stay"])].append(r["outcome"] != "HUMAN")
    out["genuine_per_stay"] = {"stays": len(per_stay),
                               "never_a_key": sum(1 for v in per_stay.values() if not any(v)),
                               "always_a_key": sum(1 for v in per_stay.values() if all(v)),
                               "sessions_per_stay_mean": round(sum(len(v) for v in per_stay.values()) / len(per_stay), 2)}
    perf = collections.defaultdict(list)
    for r in by_run.get("genuine_perfect", []):
        perf[(r["hotel"], r["stay"])].append(r["outcome"])
    out["perfect_guest_per_stay"] = {"stays": len(perf),
                                     "never_full": sum(1 for v in perf.values() if "FULL" not in v),
                                     "never_any_key": sum(1 for v in perf.values() if all(o == "HUMAN" for o in v))}

    # --- 2. every rate dict in the JSON: Wilson re-derived two ways
    bad, n_checked, worst = [], 0, 0.0
    for p, r in walk_rates(doc):
        if r["n"] in (0, None):
            continue
        n_checked += 1
        c_lo, c_hi = wilson_closed(r["k"], r["n"])
        b_lo, b_hi = wilson_root(r["k"], r["n"])
        dev = max(abs(c_lo - r["lo"]), abs(c_hi - r["hi"]), abs(r["k"] / r["n"] - r["rate"]))
        worst = max(worst, dev)
        if dev > 2e-6 or abs(c_lo - b_lo) > 1e-9 or abs(c_hi - b_hi) > 1e-9:
            bad.append({"path": p, "json": r, "closed": [c_lo, c_hi], "root": [b_lo, b_hi]})
    out["wilson"] = {"rate_dicts_checked": n_checked, "mismatches": bad[:50], "n_mismatches": len(bad),
                     "max_abs_deviation": worst,
                     "note": "JSON rounds to 6 decimals; a deviation up to 5e-7 is rounding"}
    # --- 3. the headline strings vs the numbers (each percentage in the headline list must appear in the metrics)
    hl_nums = []
    for h in doc.get("headline", []):
        for m in re.finditer(r"(\d+(?:\.\d+)?)% \[(\d+(?:\.\d+)?)[–-](\d+(?:\.\d+)?)\]", h):
            hl_nums.append((h[:60], m.group(0)))
    out["headline_interval_strings"] = len(hl_nums)
    # --- 4. ten_thousand_nights.csv agrees with sessions.csv.gz (same persona outcome mix within sampling)
    ttn = collections.defaultdict(collections.Counter)
    with (ORIG_DATA / "ten_thousand_nights.csv").open(encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            ttn[r["persona"]][r["outcome"]] += 1
    out["ten_thousand_nights"] = {k: dict(v) for k, v in ttn.items()}
    (CHECK / "recompute.json").write_text(json.dumps(out, ensure_ascii=False, indent=1, default=str) + "\n",
                                          encoding="utf-8")
    print(json.dumps({"rows": len(rows), "json_n": doc["n"], "wilson_checked": n_checked,
                      "wilson_mismatches": len(bad), "max_dev": worst,
                      "persona_counts_match": {k: v["counts_match_json"] for k, v in comp.items()}}, indent=1))
    for k, v in wald.items():
        print(k, pct(v["reached_full_bar"], 4), "mean2^s normal", {x: round(y, 3) for x, y in
              v["mean_2_pow_score_normal_ci"].items() if isinstance(y, float)},
              "boot", {x: round(y, 3) if isinstance(y, float) else y for x, y in v["mean_2_pow_score_bootstrap"].items()})
    return out


# ====================================================================== rerun
def _strip(o, drop=("runtime_seconds", "processes", "generated_at", "simulated_at", "seconds")):
    if isinstance(o, dict):
        return {k: _strip(v, drop) for k, v in o.items() if k not in drop}
    if isinstance(o, list):
        return [_strip(v, drop) for v in o]
    return o


def _diff(a, b, path="", out=None, limit=200):
    out = [] if out is None else out
    if len(out) >= limit:
        return out
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b:
                out.append({"path": f"{path}.{k}", "a": a.get(k, "<missing>"), "b": b.get(k, "<missing>")})
            else:
                _diff(a[k], b[k], f"{path}.{k}", out, limit)
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            out.append({"path": path, "a": f"len {len(a)}", "b": f"len {len(b)}"})
        for i, (x, y) in enumerate(zip(a, b)):
            _diff(x, y, f"{path}[{i}]", out, limit)
    elif a != b:
        out.append({"path": path, "a": a, "b": b})
    return out


def cmd_rerun(a) -> dict:
    sim = load_sim()
    out_dir = CHECK / f"rerun-seed{a.seed}"
    redirect(sim, out_dir)
    t0 = time.time()
    argv = ["--seed", str(a.seed), "--jobs", str(a.jobs)] + (["--quick"] if a.quick else [])
    print("rerun simulate.py", argv, "->", out_dir, flush=True)
    sim.main(argv)
    res = {"argv": argv, "seconds": round(time.time() - t0, 1), "out_dir": str(out_dir)}
    if a.seed == 1 and not a.quick:
        orig = json.loads((ORIG_DATA / "summary.json").read_text(encoding="utf-8"))
        mine = json.loads((out_dir / "summary.json").read_text(encoding="utf-8"))
        d = _diff(_strip(orig), _strip(mine))
        res["summary_differences"] = d
        res["summary_identical"] = not d
        r1 = gzip.open(ORIG_DATA / "sessions.csv.gz", "rt", encoding="utf-8").read()
        r2 = gzip.open(out_dir / "sessions.csv.gz", "rt", encoding="utf-8").read()
        res["sessions_csv_identical"] = r1 == r2
        res["sessions_rows"] = [r1.count("\n"), r2.count("\n")]
        if r1 != r2:
            l1, l2 = r1.splitlines(), r2.splitlines()
            res["sessions_first_diffs"] = [(i, x, y) for i, (x, y) in enumerate(zip(l1, l2)) if x != y][:20]
        t1 = (ORIG_DATA / "ten_thousand_nights.csv").read_bytes()
        t2 = (out_dir / "ten_thousand_nights.csv").read_bytes()
        res["ten_thousand_nights_identical"] = t1 == t2
        # the hotels regenerated from gen_hotel.py vs the simulation's copies
        hd = []
        for d in sorted((TMPC / "hotels").glob("hotel-*")):
            od = SRC / "data" / "eval" / "tmp-simulate" / "hotels" / d.name
            for f in ("pms.json", "pos.jsonl", "minibar.jsonl", "requests.jsonl", "hemy_checkin.jsonl"):
                if (d / f).exists() and (od / f).exists() and (d / f).read_bytes() != (od / f).read_bytes():
                    hd.append(f"{d.name}/{f}")
        res["hotel_files_differing_from_simulation_copies"] = hd
    (CHECK / f"rerun-seed{a.seed}.json").write_text(json.dumps(res, ensure_ascii=False, indent=1, default=str) + "\n",
                                                   encoding="utf-8")
    print(json.dumps({k: v for k, v in res.items() if k not in ("summary_differences",)}, indent=1, default=str)[:4000])
    return res


# ====================================================================== attack
def cmd_attack(a) -> dict:
    """New attackers on fresh copies of the same generated hotels (seeds 1001..1016), real engine, replay porter."""
    sim = load_sim()
    redirect(sim, CHECK / "attack")
    now = datetime.combine(date.fromisoformat("2026-12-04"), datetime.min.time().replace(hour=23, minute=30),
                           tzinfo=sim.TZ)
    hotels = sim.build_hotels([a.hotel_base + i for i in range(1, a.hotels + 1)], now, TMPC / "hotels")
    ref_dirs = sim.build_hotels([a.hotel_base + 500 + i for i in range(1, a.ref_hotels + 1)], now, TMPC / "hotels")
    ref = sim.build_reference(ref_dirs, now)

    # --- the rank learner's training: on the reference hotels, every question the engine would ask (taps "I don't
    # know", which adds 0 bits, so each session shows its full sequence), where the true option sits in the
    # popularity ranking of the shown options (popularity = the same in-hotel shares the smart stranger uses)
    def ranks(cur, sh, rng):
        vals = [(o["id"], sh.get(o["value"], 0.0), rng.random()) for o in cur["options"]]
        vals.sort(key=lambda x: (-x[1], x[2]))           # most common first, ties at random
        return [v[0] for v in vals]

    train = collections.defaultdict(collections.Counter)    # (tid, k) -> Counter(rank of the truth)
    rng_t = random.Random(f"{a.seed}/train")
    n_train = 0

    async def train_hotel(h):
        nonlocal n_train
        for s in [x for x in h.hotel.in_house() if x.get("room")]:
            h.wipe()

            def tapper(cur, t=s):
                order = ranks(cur, h.world.shares(cur["tid"], t), rng_t)
                tr = [order.index(i) for i in cur["true_ids"]]
                train[(cur["tid"], len(cur["options"]))][min(tr)] += 1
                return "dk"
            await h.play(s["room"], "en", tapper)
            n_train += 1

    kinds = [k for k in a.kinds.split(",") if k]
    for d in (ref_dirs[: a.train_hotels] if "rank_learner" in kinds else []):
        h = sim.Harness(d, TMPC / "state" / f"train-{d.name}-{os.getpid()}", now, f"{a.seed}/train/{d.name}", "replay",
                        None)
        try:
            asyncio.run(train_hotel(h))
        finally:
            h.close()
    policy = {}
    for (tid, k), c in train.items():
        tot = sum(c.values())
        best_rank, cnt = c.most_common(1)[0]
        policy[(tid, k)] = best_rank
    pol_json = {f"{tid}|k={k}": {"rank_tapped": policy[(tid, k)], "n": sum(c.values()),
                                 "truth_rank_shares": {r: round(v / sum(c.values()), 3) for r, v in sorted(c.items())}}
                for (tid, k), c in sorted(train.items())}

    def tap_attack(kind, cur, target, world, rng):
        if kind == "smart":
            return sim._best(cur, world.shares(cur["tid"], target), rng)
        if kind == "odd_one_out":
            sh = world.shares(cur["tid"], target)
        elif kind == "odd_one_out_ref":
            sh = world.oracle_shares(cur["tid"], target)
        elif kind == "rank_learner":
            order = ranks(cur, world.shares(cur["tid"], target), rng)
            r = policy.get((cur["tid"], len(cur["options"])))
            if r is None:
                return sim._best(cur, world.shares(cur["tid"], target), rng)
            return order[min(r, len(order) - 1)]
        else:
            raise ValueError(kind)
        vals = [(o["id"], sh.get(o["value"], 0.0)) for o in cur["options"]]
        low = min(s for _, s in vals)
        return rng.choice([i for i, s in vals if s == low])

    recs = collections.defaultdict(list)
    per_t = {k: collections.defaultdict(lambda: {"n": 0, "right": 0, "lr": [], "ps": []}) for k in kinds}

    async def run_hotel(h, kind, rng):
        for s in [x for x in h.hotel.in_house() if x.get("room")]:
            for _ in range(a.per_target):
                h.wipe()
                res = await h.play(s["room"], "en", lambda cur, t=s: tap_attack(kind, cur, t, h.world, rng))
                recs[kind].append({"hotel": h.state_dir.name, "stay": s["stay_id"], "party": sim.party_kind(s),
                                   "outcome": res["outcome"], "stop": res["stop"], "score": res["score"],
                                   "n": res["n"], "trace": res["trace"]})
                for tid, _fam, r_, delta, _sc, ps, _k in res["trace"]:
                    e = per_t[kind][tid]
                    e["n"] += 1
                    e["right"] += r_ == "R"
                    e["lr"].append(2.0 ** delta)
                    e["ps"].append(ps)

    t0 = time.time()
    for kind in kinds:
        for d in hotels:
            h = sim.Harness(d, TMPC / "state" / f"att-{kind}-{d.name}-{os.getpid()}", now,
                            f"{a.seed}/{kind}/{d.name}", "replay", ref)
            rng = random.Random(f"{a.seed}/{kind}/{d.name}/taps")
            try:
                asyncio.run(run_hotel(h, kind, rng))
            finally:
                h.close()
        print(f"  {kind}: {len(recs[kind])} sessions, {time.time() - t0:.0f} s", flush=True)
    res = {"setup": {"hotels": [d.name for d in hotels], "reference_hotels_for_learning": a.train_hotels,
                     "train_sessions": n_train, "per_target": a.per_target, "seed": a.seed,
                     "lockout_at": now.isoformat(), "engine": "hemy.engine.LostKeyEngine, replay porter, seeded rng",
                     "author_tool": "claude"},
           "policy": pol_json, "attackers": {}}
    for kind in kinds:
        rs = recs[kind]
        n = len(rs)
        c = collections.Counter(r["outcome"] for r in rs)
        lr = [2.0 ** r["score"] for r in rs]
        temps = []
        for tid, e in sorted(per_t[kind].items(), key=lambda kv: -kv[1]["n"]):
            m = mean_ci(e["lr"])
            temps.append({"template": tid, "answers": e["n"], "right": rate(e["right"], e["n"]),
                          "model_p_stranger_mean": round(sum(e["ps"]) / len(e["ps"]), 4),
                          "mean_lr": m["mean"], "lr_lo": m["lo"], "lr_hi": m["hi"]})
        res["attackers"][kind] = {
            "n": n, "full": rate(c["FULL"], n), "limited": rate(c["LIMITED"], n),
            "any_key": rate(c["FULL"] + c["LIMITED"], n),
            "reached_full_bar": rate(sum(r["stop"] == "full_bar" for r in rs), n),
            "reached_limited_bar": rate(sum(r["score"] >= math.log2(100) for r in rs), n),
            "mean_2_pow_score_end": mean_ci(lr),
            "mean_2_pow_score_bootstrap": bootstrap_mean(lr, 1000, f"{a.seed}/att/{kind}") if lr else None,
            "right_rate_all_answers": rate(sum(e["right"] for e in per_t[kind].values()),
                                           sum(e["n"] for e in per_t[kind].values())),
            "mean_model_p_stranger": (sum(sum(e["ps"]) for e in per_t[kind].values())
                                      / max(1, sum(e["n"] for e in per_t[kind].values()))),
            "per_template": temps,
            "by_party": {pk: {"n": len(sub), "any_key": rate(sum(r["outcome"] != "HUMAN" for r in sub), len(sub)),
                              "full": rate(sum(r["outcome"] == "FULL" for r in sub), len(sub))}
                         for pk in ("solo", "couple", "family")
                         for sub in [[r for r in rs if r["party"] == pk]] if sub},
        }
        A = res["attackers"][kind]
        print(f"{kind:16s} n={n} full {pct(A['full'], 3)} any {pct(A['any_key'], 2)} "
              f"E[2^S] {A['mean_2_pow_score_end']['mean']:.2f} [{A['mean_2_pow_score_end']['lo']:.2f}-"
              f"{A['mean_2_pow_score_end']['hi']:.2f}] right {pct(A['right_rate_all_answers'])} vs model "
              f"{A['mean_model_p_stranger']:.3f}", flush=True)
    res["seconds"] = round(time.time() - t0, 1)
    tag = (f"attack-seed{a.seed}-{'+'.join(kinds)}-pt{a.per_target}-h{a.hotels}"
           + (f"-base{a.hotel_base}" if a.hotel_base != 1000 else ""))
    with gzip.open(CHECK / f"{tag}-sessions.jsonl.gz", "wt", encoding="utf-8") as fh:
        for kind in kinds:
            for r in recs[kind]:
                fh.write(json.dumps({"attacker": kind, **r}, ensure_ascii=False) + "\n")
    (CHECK / f"{tag}.json").write_text(json.dumps(res, ensure_ascii=False, indent=1, default=str) + "\n",
                                                    encoding="utf-8")
    return res


# ====================================================================== isolation
def cmd_isolation(a) -> dict:
    out = {}
    run_start = datetime.fromisoformat("2026-12-04T18:01:00+01:00")    # first generated hotel of the simulation
    for folder in (SRC / "hotel", REPO / "state"):
        files = []
        for p in sorted(folder.rglob("*")) if folder.exists() else []:
            if p.is_file():
                m = datetime.fromtimestamp(p.stat().st_mtime).astimezone()
                files.append({"file": str(p.relative_to(REPO)), "mtime": m.isoformat(timespec="seconds"),
                              "after_sim_start": m >= run_start,
                              "sha12": hashlib.sha256(p.read_bytes()).hexdigest()[:12]})
        out[str(folder.relative_to(REPO))] = files
    code = (SRC / "tools" / "eval" / "simulate.py").read_text(encoding="utf-8")
    out["simulate_py_mentions_src_hotel_writes"] = [ln.strip() for ln in code.splitlines()
                                                    if 'SRC / "hotel"' in ln]
    out["simulate_py_mentions_repo_state"] = [ln.strip() for ln in code.splitlines()
                                              if re.search(r'REPO\s*/\s*"state"', ln)]
    # state/live server.pid belongs to whom
    pidf = REPO / "state" / "live" / "server.pid"
    if pidf.exists():
        pid = pidf.read_text().strip()
        out["state_live_server_pid"] = pid
        try:
            out["state_live_server_cmd"] = Path(f"/proc/{pid}/cmdline").read_bytes().replace(b"\0", b" ").decode()[:200]
        except OSError:
            out["state_live_server_cmd"] = "not running"
    out["sim_http_server_pid_1248878_running"] = Path("/proc/1248878").exists()
    try:
        import subprocess
        ss = subprocess.run(["ss", "-ltn"], capture_output=True, text=True, timeout=5).stdout
        out["port_8031_listening"] = ":8031 " in ss
    except Exception as e:  # noqa: BLE001
        out["port_8031_listening"] = f"unknown: {e!r}"
    (CHECK / "isolation.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: (v if not isinstance(v, list) or len(v) < 12 else f"{len(v)} files") for k, v in out.items()},
                     indent=1, default=str)[:3000])
    return out


# ====================================================================== overlap
def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^0-9a-zäöüéèàç' ]", " ", s.lower())).strip()


def cmd_overlap(a) -> dict:
    sim = load_sim()
    remarks = list(sim.STEER_REMARKS)
    ft = SRC / "data" / "finetune"
    texts = []
    for p in sorted(ft.rglob("*.jsonl")):
        with p.open(encoding="utf-8") as fh:
            for i, line in enumerate(fh):
                try:
                    rec = json.loads(line)
                except json.JSONDecodeError:
                    continue
                blob = json.dumps(rec, ensure_ascii=False)
                texts.append((str(p.relative_to(SRC)), i, blob))
    out = {"remarks": remarks, "finetune_files": sorted({t[0] for t in texts}), "finetune_rows": len(texts), "hits": {}}
    for r in remarks:
        nr = _norm(r)
        exact = [(f, i) for f, i, b in texts if r in b]
        # near duplicates: any quoted string in a row within ratio >= 0.85 of the remark
        near = []
        key = max(nr.split(), key=len)          # the most distinctive word of the remark as a cheap pre-filter
        for f, i, b in texts:
            if key not in b.lower():
                continue
            for q in re.findall(r'"((?:[^"\\]|\\.){8,200})"', b):
                if abs(len(q) - len(r)) > 25 or " " not in q.strip():   # identifiers such as room_service are no text
                    continue
                ratio = difflib.SequenceMatcher(None, nr, _norm(q)).ratio()
                if ratio >= 0.85:
                    near.append({"file": f, "row": i, "text": q[:120], "ratio": round(ratio, 3)})
                    break
        out["hits"][r] = {"exact_rows": len(exact), "exact_examples": exact[:5], "near_rows": len(near),
                          "near_examples": near[:5]}
    (CHECK / "overlap.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({r: {k: v for k, v in h.items() if k in ("exact_rows", "near_rows")} for r, h in out["hits"].items()},
                     indent=1))
    return out


# ====================================================================== recheck (second checker run, 4 Dec ~19:35)
# Written fresh after the restart: it shares no helper with the code above (own CSV reader, own aggregation, a third
# Wilson implementation), so an error in the first run's helpers cannot hide an error in the section.
def wilson_quadratic(k: int, n: int, z: float = Z95):
    """Wilson interval as the two roots of (n + z^2) p^2 - (2k + z^2) p + k^2/n = 0 (numpy.roots)."""
    import numpy as np
    if n <= 0:
        return None, None
    r = sorted(float(x.real) for x in np.roots([n + z * z, -(2 * k + z * z), k * k / n]))
    return max(0.0, r[0]), min(1.0, r[-1])


def _rq(k: int, n: int) -> dict:
    lo, hi = wilson_quadratic(k, n)
    return {"k": int(k), "n": int(n), "rate": k / n if n else None, "lo": lo, "hi": hi}


def _s(r: dict, d: int = 1) -> str:
    return f"{100 * r['rate']:.{d}f}% [{100 * r['lo']:.{d}f}-{100 * r['hi']:.{d}f}] ({r['k']}/{r['n']})"


def _same(mine: dict, theirs: dict) -> bool:
    return (mine["k"] == theirs["k"] and mine["n"] == theirs["n"] and abs(mine["lo"] - theirs["lo"]) < 1e-6
            and abs(mine["hi"] - theirs["hi"]) < 1e-6)


def cmd_recheck(a) -> dict:
    import numpy as np
    doc = json.loads(ORIG_JSON.read_text(encoding="utf-8"))
    M = doc["metrics"]
    P, W, L = M["personas"], M["wald_check"], M["limits"]
    with gzip.open(ORIG_DATA / "sessions.csv.gz", "rt", encoding="utf-8", newline="") as fh:
        rd = csv.reader(fh)
        hdr = next(rd)
        ix = {c: i for i, c in enumerate(hdr)}
        rows = [dict(zip(hdr, r)) for r in rd]
    runs = collections.defaultdict(list)
    for r in rows:
        runs[r["run"]].append(r)
    out = {"checked_at": datetime.now().astimezone().replace(microsecond=0).isoformat(), "rows": len(rows),
           "json_n": doc["n"], "checks": []}

    def check(label, mine, theirs, extra=None):
        ok = _same(mine, theirs) if isinstance(theirs, dict) and "k" in theirs else (mine == theirs)
        out["checks"].append({"label": label, "mine": _s(mine, 3) if isinstance(mine, dict) else mine,
                              "json": _s(theirs, 3) if isinstance(theirs, dict) and "k" in theirs else theirs,
                              "match": bool(ok), **(extra or {})})
        return ok

    def cnt(run, pred):
        rs = runs[run]
        return _rq(sum(1 for r in rs if pred(r)), len(rs))

    full = lambda r: r["outcome"] == "FULL"            # noqa: E731
    lim = lambda r: r["outcome"] == "LIMITED"          # noqa: E731
    anyk = lambda r: r["outcome"] in ("FULL", "LIMITED")   # noqa: E731
    # every persona run: seq must be 1 (independent first sessions on a fresh night)
    out["persona_runs_all_first_sessions"] = {k: all(r["seq"] == "1" for r in runs[k]) for k in P}
    # 1. persona outcome rates (headline and table)
    for k in P:
        check(f"{k} full", cnt(k, full), P[k]["full"])
        check(f"{k} limited", cnt(k, lim), P[k]["limited"])
        check(f"{k} any_key", cnt(k, anyk), P[k]["any_key"])
        qs = [int(r["n"]) for r in runs[k] if r["stop"] != "blocked"]
        check(f"{k} mean questions", round(sum(qs) / len(qs), 3), P[k]["questions"]["mean"])
    # 2. Wald / Ville from the score column
    for k in W:
        rs = runs[k]
        check(f"{k} reached full bar", _rq(sum(r["stop"] == "full_bar" for r in rs), len(rs)), W[k]["reached_full_bar"])
        lr = np.array([2.0 ** float(r["score"]) for r in rs])
        m, sd = lr.mean(), lr.std(ddof=1)
        h = Z95 * sd / math.sqrt(len(lr))
        g = np.random.default_rng(a.seed * 7919 + len(rs))
        boot = np.array([lr[g.integers(0, len(lr), len(lr))].mean() for _ in range(1000)])
        e = W[k]["mean_2_pow_score_end"]
        check(f"{k} mean 2^score (normal CI)", [round(m, 3), round(m - h, 3), round(m + h, 3)],
              [round(e["mean"], 3), round(e["lo"], 3), round(e["hi"], 3)],
              {"bootstrap_95": [round(float(np.quantile(boot, 0.025)), 3), round(float(np.quantile(boot, 0.975)), 3)],
               "max_single": round(float(lr.max()), 1),
               "share_of_sum_top_1pct": round(float(np.sort(lr)[::-1][: max(1, len(lr) // 100)].sum() / lr.sum()), 3),
               "scores_rounded_to_4_decimals_in_csv": True})
        check(f"{k} reached limited bar", _rq(sum(float(r["score"]) >= math.log2(100) for r in rs), len(rs)),
              W[k]["reached_limited_bar"])
    # 3. e-mail holder on stays with nothing logged in the hotel yet
    for row in M["sensitivity"]["in_hotel_data"]:
        k, lbl = row["persona"], row["in_hotel_events"]
        sub = [r for r in runs[k] if (int(r["events"] or 0) == 0) == (lbl == "none logged")]
        check(f"{k} ({lbl}) any_key", _rq(sum(anyk(r) for r in sub), len(sub)), row["any_key"])
        check(f"{k} ({lbl}) full", _rq(sum(full(r) for r in sub), len(sub)), row["full"])
    # 4. limits
    for sc in ("genuine_retry", "stranger_retry", "genuine_after_stranger", "watcher_after_guest"):
        rs = runs[f"second:{sc}"]
        sec = [r for r in rs if r["seq"] == "2"]
        thr = [r for r in rs if r["seq"] == "3"]
        check(f"{sc} second FULL issued", _rq(sum(full(r) for r in sec), len(sec)), L[sc]["second_full_issued"])
        check(f"{sc} second LIMITED", _rq(sum(lim(r) for r in sec), len(sec)), L[sc]["second"]["limited"])
        check(f"{sc} third refused", _rq(sum(r["stop"] == "blocked" and "room_session_limit" in r["caps"].split("|")
                                             for r in thr), len(thr)), L[sc]["third_refused"])
        if sc == "genuine_retry":
            first = [r for r in rs if r["seq"] == "1"]
            out["genuine_retry_first_sessions_all_human"] = all(r["outcome"] == "HUMAN" for r in first)
    for nm in ("spree:smart_stranger", "spree:naive_stranger"):
        nights = collections.defaultdict(list)
        for r in runs[nm]:
            nights[(r["hotel"], r["spree_night"])].append(r)
        att = [[r for r in v if r["persona"] != "genuine"] for v in nights.values()]
        real = [[r for r in v if r["stop"] != "blocked"] for v in att]
        check(f"{nm} nights with any key", _rq(sum(any(anyk(r) for r in v) for v in real), len(real)),
              L[nm]["nights_with_any_key"])
        check(f"{nm} sessions before lock (mean)", round(sum(len(v) for v in real) / len(real), 3),
              L[nm]["sessions_before_lock"]["mean"])
        after = [r for v in nights.values() for r in v if r["persona"] == "genuine"]
        check(f"{nm} genuine after lock blocked", _rq(sum(r["stop"] == "blocked" and "global_lock" in r["caps"]
                                                         for r in after), len(after)),
              L[nm]["genuine_after_lock_blocked"])
    for m_ in (3, 5):
        nights = collections.defaultdict(list)
        for r in runs[f"guest_nights:{m_}"]:
            nights[(r["hotel"], r["spree_night"])].append(r)
        check(f"guest_nights {m_} lock triggered",
              _rq(sum(sum(r["outcome"] == "HUMAN" and r["stop"] != "blocked" for r in v) >= 3 for v in nights.values()),
                  len(nights)), L[f"guest_nights_{m_}"]["nights_where_lock_triggered"])
        rs = runs[f"guest_nights:{m_}"]
        check(f"guest_nights {m_} guests blocked", _rq(sum(r["stop"] == "blocked" for r in rs), len(rs)),
              L[f"guest_nights_{m_}"]["guests_blocked_by_lock"])
    unk = runs["unknown_room"]
    check("unknown room key issued", _rq(sum(r["outcome"] != "HUMAN" for r in unk), len(unk)),
          L["unknown_room"]["key_issued"])
    # 5. derived 5 of 5
    dg = cnt("demo_genuine", anyk)
    check("five of five (estimate, lo, hi)", [round(dg["rate"] ** 5, 4), round(dg["lo"] ** 5, 4), round(dg["hi"] ** 5, 4)],
          [M["derived"]["five_of_five_desk_guests_get_a_key"][x] for x in ("estimate", "lo", "hi")])
    check("five of five if recall perfect", round(cnt("demo_perfect", anyk)["rate"] ** 5, 4),
          M["derived"]["five_of_five_if_recall_perfect"])
    # 6. strata claimed in the caveats (night of stay, party)
    g = runs["genuine"]
    out["genuine_by_night"] = {str(v): _s(_rq(sum(anyk(r) for r in g if (r["night"] if int(r["night"]) < 3 else "3+") == v),
                                              sum(1 for r in g if (r["night"] if int(r["night"]) < 3 else "3+") == v)))
                               for v in ("1", "2", "3+")}
    out["genuine_by_party"] = {p: _s(_rq(sum(anyk(r) for r in g if r["party"] == p), sum(1 for r in g if r["party"] == p)))
                               for p in ("solo", "couple", "family")}
    # 7. booking-only shares, from the 10,000-session sample (it has the per-answer families; sessions.csv has none)
    inh = {"minibar", "bar", "restaurant", "room_service", "charges", "requests", "hemy"}
    ttn = collections.defaultdict(list)
    with (ORIG_DATA / "ten_thousand_nights.csv").open(encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            ttn[r["persona"]].append(r)
    for k in ("genuine", "email_holder"):
        fulls = [r for r in ttn[k] if r["outcome"] == "FULL"]
        b = sum(1 for r in fulls if not any(x == "R" and f in inh for x, f in zip(r["answers"], r["families"].split(";"))))
        out.setdefault("booking_only_share_of_full_10k_sample", {})[k] = {
            "sample": _s(_rq(b, len(fulls))), "json_all_sessions": _s(P[k]["full_booking_only_share_of_full"])}
    # 8. every {k, n, rate, lo, hi} in the section: Wilson by the quadratic's roots
    bad, n_rates = [], 0
    for path, r in walk_rates(doc):
        if not r.get("n"):
            continue
        n_rates += 1
        lo, hi = wilson_quadratic(r["k"], r["n"])
        if abs(lo - r["lo"]) > 1e-6 or abs(hi - r["hi"]) > 1e-6 or abs(r["k"] / r["n"] - r["rate"]) > 1e-6:
            bad.append({"path": path, "json": r, "quadratic": [lo, hi]})
    out["wilson_all_rate_dicts"] = {"checked": n_rates, "mismatches": len(bad), "examples": bad[:10]}
    # 9. clustering: Wilson treats each of ~25 sessions per stay as independent (494 stays, 16 hotels)
    def cboot(run, pred, by):
        grp = collections.defaultdict(lambda: [0, 0])
        for r in runs[run]:
            key = r["hotel"] if by == "hotel" else (r["hotel"], r["stay"])
            grp[key][0] += pred(r)
            grp[key][1] += 1
        v = np.array(list(grp.values()), dtype=float)
        gg = np.random.default_rng(a.seed * 104729 + len(v))
        est = []
        for _ in range(2000):
            s_ = v[gg.integers(0, len(v), len(v))]
            est.append(s_[:, 0].sum() / s_[:, 1].sum())
        return {"clusters": len(v), "lo": round(float(np.quantile(est, 0.025)), 4),
                "hi": round(float(np.quantile(est, 0.975)), 4)}
    out["cluster_bootstrap"] = {f"{run}.{nm_}": {"wilson": _s(cnt(run, pred)), "by_stay": cboot(run, pred, "stay"),
                                                 "by_hotel": cboot(run, pred, "hotel")}
                                for run, nm_, pred in (("genuine", "any_key", anyk), ("genuine", "full", full),
                                                       ("email_holder_steer", "any_key", anyk),
                                                       ("email_holder", "any_key", anyk),
                                                       ("demo_genuine", "any_key", anyk),
                                                       ("coguest", "any_key", anyk))}
    out["distinct_stays"] = {k: len({(r["hotel"], r["stay"]) for r in runs[k]})
                             for k in ("genuine", "smart_stranger", "naive_stranger", "oracle_stranger", "companion",
                                       "colleague", "email_holder", "demo_genuine")}
    # 10. the first run's full rerun (seed 1): identical files?
    rr = CHECK / "rerun-seed1"
    if rr.exists():
        def h_gz(p):
            return hashlib.sha256(gzip.open(p, "rb").read()).hexdigest()
        def h_raw(p):
            return hashlib.sha256(p.read_bytes()).hexdigest()
        s0 = _strip(json.loads((ORIG_DATA / "summary.json").read_text(encoding="utf-8")))
        s1 = _strip(json.loads((rr / "summary.json").read_text(encoding="utf-8")))
        out["rerun_seed1"] = {"sessions_csv_same_content": h_gz(ORIG_DATA / "sessions.csv.gz") == h_gz(rr / "sessions.csv.gz"),
                              "ten_thousand_nights_same_bytes": h_raw(ORIG_DATA / "ten_thousand_nights.csv")
                              == h_raw(rr / "ten_thousand_nights.csv"),
                              "personas_json_same_bytes": h_raw(ORIG_DATA / "personas.json") == h_raw(rr / "personas.json"),
                              "summary_same_except_runtime": s0 == s1,
                              "rerun_files_written": datetime.fromtimestamp((rr / "summary.json").stat().st_mtime)
                              .astimezone().isoformat(timespec="seconds")}
    # 11. isolation now: src/hotel unchanged since the first run's snapshot, nothing of ours in ./state
    iso = json.loads((CHECK / "isolation.json").read_text(encoding="utf-8")) if (CHECK / "isolation.json").exists() else {}
    snap = {x["file"]: x["sha12"] for x in iso.get("src/hotel", [])}
    now_h = {str(p.relative_to(REPO)): hashlib.sha256(p.read_bytes()).hexdigest()[:12]
             for p in sorted((SRC / "hotel").iterdir()) if p.is_file()}
    newest = max(datetime.fromtimestamp(p.stat().st_mtime) for p in (SRC / "hotel").iterdir() if p.is_file())
    out["isolation_now"] = {"src_hotel_same_as_19_05_snapshot": snap == now_h,
                            "src_hotel_newest_mtime": newest.astimezone().isoformat(timespec="seconds"),
                            "state_folders": sorted(p.name for p in (REPO / "state").iterdir()) if (REPO / "state").exists() else []}
    out["summary"] = {"checks": len(out["checks"]), "mismatches": [c for c in out["checks"] if not c["match"]]}
    (CHECK / "recheck.json").write_text(json.dumps(out, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    print(json.dumps({"rows": out["rows"], "checks": len(out["checks"]), "mismatches": out["summary"]["mismatches"],
                      "wilson": {k: v for k, v in out["wilson_all_rate_dicts"].items() if k != "examples"},
                      "rerun_seed1": out.get("rerun_seed1"), "isolation_now": out["isolation_now"]}, indent=1, default=str))
    return out


def cmd_replicate(a) -> dict:
    """simulate.py's own plan on NEW generated hotels (seeds <seed>001..<seed>016), selected runs only. Wilson
    intervals cover only the Monte Carlo error of one set of 16 hotels; this shows how far the rates move with
    another draw of hotels. Uses the simulation's code unchanged (load_sim), the checker's folders only."""
    import multiprocessing as mp
    sim = load_sim()
    out_dir = CHECK / f"replicate-seed{a.seed}"
    redirect(sim, out_dir)
    now = datetime.combine(date.fromisoformat("2026-12-04"), datetime.min.time().replace(hour=23, minute=30),
                           tzinfo=sim.TZ)
    t0 = time.time()
    hotel_dirs = sim.build_hotels([a.seed * 1000 + i for i in range(1, a.hotels + 1)], now, TMPC / "hotels")
    demo_dirs = sim.build_demo_hotels(hotel_dirs, now)
    if a.prepare_only:   # also the reference hotels the attack subcommand needs, so parallel runs never race
        sim.build_hotels([a.seed * 1000 + 500 + i for i in range(1, a.ref_hotels + 1)], now, TMPC / "hotels")
        print(f"prepared hotels in {time.time() - t0:.0f} s", flush=True)
        return {}
    tasks, _targets = sim.plan(argparse.Namespace(quick=False, seed=a.seed), now, hotel_dirs, demo_dirs, {})
    want = [x for x in a.runs.split(",") if x]
    tasks = [dict(t, memo=True) for t in tasks if t["name"] in want]
    print(f"replicate seed {a.seed}: {len(tasks)} tasks ({', '.join(want)}) on {a.jobs} processes", flush=True)
    R = collections.defaultdict(list)
    with mp.get_context("fork").Pool(a.jobs) as pool:
        for res in pool.imap_unordered(sim.run_task, tasks):
            R[res["name"]].extend(res["records"])
    orig = json.loads(ORIG_JSON.read_text(encoding="utf-8"))
    P0, W0 = orig["metrics"]["personas"], orig["metrics"]["wald_check"]
    res = {"seed": a.seed, "hotels": [d.name for d in hotel_dirs], "seconds": round(time.time() - t0, 1),
           "lockout_at": now.isoformat(), "code": "src/tools/eval/simulate.py (unchanged, loaded read-only)",
           "runs": {}}

    def z2(k1, n1, k2, n2):   # two-proportion z statistic (pooled)
        p = (k1 + k2) / (n1 + n2)
        se = math.sqrt(p * (1 - p) * (1 / n1 + 1 / n2)) if 0 < p < 1 else 0.0
        return round((k1 / n1 - k2 / n2) / se, 2) if se else 0.0
    for name in want:
        recs = R.get(name, [])
        if not recs:
            continue
        s = sim.summarize(recs)
        row = {"n": s["n"], "stays": len({(r["hotel"], r.get("stay")) for r in recs})}
        for o in ("full", "limited", "any_key"):
            mine = _rq(s[o]["k"], s[o]["n"])
            row[o] = _s(mine, 2)
            if name in P0:
                th = P0[name][o]
                row[f"{o}_seed1"] = _s(_rq(th["k"], th["n"]), 2)
                row[f"{o}_z_vs_seed1"] = z2(mine["k"], mine["n"], th["k"], th["n"])
        row["mean_questions"] = s["questions"]["mean"]
        if name.endswith("stranger"):
            row["reached_full_bar"] = _s(_rq(s["reached_full_bar"]["k"], s["n"]), 4)
            lr = [2.0 ** r["score"] for r in recs]
            mc = mean_ci(lr)
            row["mean_2_pow_score"] = [round(mc["mean"], 3), round(mc["lo"], 3), round(mc["hi"], 3)]
            if name in W0:
                row["mean_2_pow_score_seed1"] = W0[name]["mean_2_pow_score_end"]["mean"]
        res["runs"][name] = row
    (CHECK / f"replicate-seed{a.seed}.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n",
                                                       encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False, indent=1), flush=True)
    return res


def cmd_http(a) -> dict:
    """The simulation's own HTTP cross-check (sim.http_check, unchanged) redirected to the checker's folders: it
    writes check-simulation/http/http_crosscheck.json and never the section JSON. Starts and stops a server on --port."""
    sim = load_sim()
    out_dir = CHECK / "http"
    redirect(sim, out_dir)
    now = datetime.combine(date.fromisoformat("2026-12-04"), datetime.min.time().replace(hour=23, minute=30),
                           tzinfo=sim.TZ)
    sim.build_hotels([a.seed * 1000 + 1], now, TMPC / "hotels")
    ns = argparse.Namespace(seed=a.seed, port=a.port)
    return sim.http_check(ns, now)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("cmd", choices=["recompute", "rerun", "attack", "isolation", "overlap", "all", "recheck",
                                    "replicate", "http"])
    ap.add_argument("--hotel-base", type=int, default=1000, help="attack: hotels <base>+1.., reference <base>+501..")
    ap.add_argument("--runs", default="genuine,genuine_perfect,smart_stranger,naive_stranger,email_holder,"
                                      "email_holder_steer,demo_genuine,coguest",
                    help="replicate: simulate.py run names to repeat on new hotels")
    ap.add_argument("--prepare-only", action="store_true", help="replicate: only build the hotels")
    ap.add_argument("--port", type=int, default=8031, help="http: port of the temporary API server")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--jobs", type=int, default=8)
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--hotels", type=int, default=16)
    ap.add_argument("--ref-hotels", type=int, default=40)
    ap.add_argument("--train-hotels", type=int, default=40)
    ap.add_argument("--per-target", type=int, default=40)
    ap.add_argument("--kinds", default="smart,odd_one_out,odd_one_out_ref,rank_learner",
                    help="attackers to run (comma separated)")
    ap.add_argument("--out", default="", metavar="DIR",
                    help="the checker's output and scratch under DIR (instead of src/data/eval/check-simulation and "
                         "src/data/eval/tmp-check-simulation)")
    ap.add_argument("--evening-server", action="store_true",
                    help="the evening's server rules (second_key=limited, hotel_lock=stop, night_call=false, "
                         "full_key_notice=false) on every engine; the default is the build as released")
    a = ap.parse_args(argv)
    global CHECK, TMPC
    if a.out:
        CHECK, TMPC = Path(a.out).resolve() / "check-simulation", Path(a.out).resolve() / "tmp-check-simulation"
    if a.evening_server:
        ENGINE_ATTRS.update({"second_key": "limited", "hotel_lock": "stop", "night_call": False,
                             "full_key_notice": False})
    CHECK.mkdir(parents=True, exist_ok=True)
    TMPC.mkdir(parents=True, exist_ok=True)
    cmds = {"recompute": cmd_recompute, "rerun": cmd_rerun, "attack": cmd_attack, "isolation": cmd_isolation,
            "overlap": cmd_overlap, "recheck": cmd_recheck, "replicate": cmd_replicate, "http": cmd_http}
    if a.cmd == "all":
        for c in ("isolation", "recompute", "overlap", "attack"):
            cmds[c](a)
    else:
        cmds[a.cmd](a)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
