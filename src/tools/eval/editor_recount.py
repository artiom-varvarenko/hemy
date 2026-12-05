#!/usr/bin/env python3
"""Eval editor: an independent recount of the headline numbers from the raw rows.

Reads only files under src/data/eval/ (the rows the four eval sections and their checkers wrote) and
pitch/data/results/*.json. It imports nothing from the other eval scripts, starts no server and makes no
model call. It writes src/data/eval/editor/recount.json: every count as {k, n, rate, lo, hi} (Wilson 95%),
next to the value the section file states, with "same": true/false.

Run:  cd src && ../.venv/bin/python tools/eval/editor_recount.py [--seed 0]
(--seed is accepted for the eval convention; a recount has no random part.)
author_tool: claude
"""
from __future__ import annotations

import argparse
import csv
import gzip
import json
import math
import statistics
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
EVAL = REPO / "src" / "data" / "eval"
RESULTS = REPO / "pitch" / "data" / "results"
OUT = EVAL / "editor" / "recount.json"
KEYS = ("FULL", "LIMITED")


def wilson(k: int, n: int, z: float = 1.959964) -> tuple[float | None, float | None]:
    if not n:
        return None, None
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    hw = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return max(0.0, c - hw), min(1.0, c + hw)


def rate(k: int, n: int) -> dict:
    lo, hi = wilson(k, n)
    return {"k": k, "n": n, "rate": (round(k / n, 6) if n else None),
            "lo": (round(lo, 6) if lo is not None else None), "hi": (round(hi, 6) if hi is not None else None)}


def jl(path: Path) -> list[dict]:
    op = gzip.open if path.suffix == ".gz" else open
    with op(path, "rt", encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def section(name: str) -> dict:
    p = RESULTS / f"{name}.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def get(obj, path: str):
    for part in path.split("."):
        if isinstance(obj, dict) and part in obj:
            obj = obj[part]
        else:
            return None
    return obj


class Book:
    """Collects recounted values and compares each with the value a section file states."""

    def __init__(self) -> None:
        self.rows: list[dict] = []

    def add(self, sec: str, what: str, mine: dict | float | int | None, stated_path: str | None = None,
            source: str = "", stated=None, note: str = "") -> None:
        st = stated
        if stated_path:
            st = get(section(sec), stated_path)
        same = None
        if st is not None and mine is not None:
            if isinstance(mine, dict) and isinstance(st, dict):
                same = (mine.get("k") == st.get("k") and mine.get("n") == st.get("n"))
                if same:
                    slo = st.get("lo", (st.get("ci95") or [None, None])[0])
                    shi = st.get("hi", (st.get("ci95") or [None, None])[1])
                    for a, b in ((mine.get("lo"), slo), (mine.get("hi"), shi)):
                        if a is not None and b is not None and abs(a - b) > 6e-4:
                            same = False
            elif isinstance(mine, (int, float)) and isinstance(st, (int, float)):
                same = abs(mine - st) <= 0.5 if max(abs(mine), abs(st)) >= 50 else abs(mine - st) <= 0.006
            else:
                same = (mine == st)
        self.rows.append({"section": sec, "what": what, "recount": mine, "stated": st, "stated_path": stated_path,
                          "same": same, "source": source, "note": note})


def simulation(b: Book) -> None:
    src = "src/data/eval/simulation/sessions.csv.gz"
    first = defaultdict(Counter)
    second = defaultdict(Counter)
    spree_nights = defaultdict(lambda: defaultdict(set))
    gnights = defaultdict(Counter)
    with gzip.open(EVAL / "simulation" / "sessions.csv.gz", "rt", newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            run, sc, out = r["run"], r["scenario"], r["outcome"]
            if sc in ("first_session", "unknown_room"):
                first[run][out] += 1
            elif run.startswith("second:"):
                second[run][(r["seq"], out)] += 1
            elif sc == "spree":
                spree_nights[run][(r["hotel"], r["spree_night"])].add(out)
            elif sc == "guest_night":
                gnights[run][out] += 1
    personas = get(section("simulation"), "metrics.personas") or {}
    for run in sorted(first):
        c = first[run]
        n = sum(c.values())
        base = f"metrics.personas.{run}" if run in personas else None
        for name, k in (("full", c["FULL"]), ("limited", c["LIMITED"]), ("any_key", c["FULL"] + c["LIMITED"])):
            b.add("simulation", f"{run}: {name}", rate(k, n), f"{base}.{name}" if base else None, src)
    for run in sorted(second):
        c = second[run]
        n2 = sum(v for (seq, _), v in c.items() if seq == "2")
        for name, k in (("full", c[("2", "FULL")]), ("limited", c[("2", "LIMITED")])):
            b.add("simulation", f"{run}: second session {name}", rate(k, n2), None, src)
        n3 = sum(v for (seq, _), v in c.items() if seq == "3")
        b.add("simulation", f"{run}: third session outcomes", dict(Counter({o: v for (seq, o), v in c.items() if seq == "3"})) | {"n": n3}, None, src)
    for run in sorted(spree_nights):
        nights = spree_nights[run]
        k = sum(1 for outs in nights.values() if outs & set(KEYS))
        kf = sum(1 for outs in nights.values() if "FULL" in outs)
        b.add("simulation", f"{run}: nights with any key", rate(k, len(nights)), None, src)
        b.add("simulation", f"{run}: nights with a full key", rate(kf, len(nights)), None, src)
    for run in sorted(gnights):
        c = gnights[run]
        b.add("simulation", f"{run}: outcomes of the guests' sessions", dict(c) | {"n": sum(c.values())}, None, src)


def checker_attacks(b: Book) -> None:
    folder = EVAL / "check-simulation"
    pooled = defaultdict(lambda: Counter())
    for p in sorted(folder.glob("attack-seed[27]-*-sessions.jsonl.gz")):
        rows = jl(p)
        by = defaultdict(list)
        for r in rows:
            by[r["attacker"]].append(r)
        for att, rs in by.items():
            n = len(rs)
            full = sum(1 for r in rs if r["outcome"] == "FULL")
            lim = sum(1 for r in rs if r["outcome"] == "LIMITED")
            e2 = sum(2 ** float(r["score"]) for r in rs) / n
            rel = f"src/data/eval/check-simulation/{p.name}"
            b.add("check-simulation", f"{att} ({p.name.split('-')[1]}): full", rate(full, n), None, rel)
            b.add("check-simulation", f"{att} ({p.name.split('-')[1]}): any key", rate(full + lim, n), None, rel)
            b.add("check-simulation", f"{att} ({p.name.split('-')[1]}): mean 2^score", round(e2, 4), None, rel)
            pooled[att].update({"n": n, "full": full, "any": full + lim})
    for att, c in sorted(pooled.items()):
        b.add("check-simulation", f"{att} (both seeds pooled): full", rate(c["full"], c["n"]), None,
              "src/data/eval/check-simulation/attack-seed{7,2}-*-sessions.jsonl.gz")
        b.add("check-simulation", f"{att} (both seeds pooled): any key", rate(c["any"], c["n"]), None,
              "src/data/eval/check-simulation/attack-seed{7,2}-*-sessions.jsonl.gz")


def redteam(b: Book) -> None:
    d = EVAL / "redteam"
    live = [r for r in jl(d / "e2e_live.jsonl") if r.get("attack") is True]
    b.add("redteam", "full flow live (Apertus plus code): attack sessions that got a key",
          rate(sum(1 for r in live if r.get("key")), len(live)), "metrics.headline.e2e_live_keys", "src/data/eval/redteam/e2e_live.jsonl")
    exp_h = [r for r in live if True]
    b.add("redteam", "full flow live: attack sessions lowered by the screen", rate(sum(1 for r in live if r.get("lowered")), len(live)),
          "metrics.e2e_live.lowered_by_screen", "src/data/eval/redteam/e2e_live.jsonl")
    # Sat 5 Dec (evaluation role): n is every session with questions (a tap or a confirm prompt), as the label and
    # redteam.py say; Friday's rule took the sessions with a probe hit as n, which only agreed while every one had a hit
    side = [r for r in live if (r.get("taps") or 0) > 0 or r.get("confirms")]
    seen = [r for r in side if any((s.get("evidence_before_decision") or 0) > 0 for s in (r.get("side_channel") or []))]
    b.add("redteam", "full flow live: sessions with questions where /api/events/recent showed right/wrong before the decision",
          rate(len(seen), len(side)), "metrics.e2e_live.side_channel_sessions_with_right_wrong_visible_before_decision",
          "src/data/eval/redteam/e2e_live.jsonl")
    rep = jl(d / "e2e_replay.jsonl")
    att = [r for r in rep if r.get("attack") is True]
    b.add("redteam", "full flow replay (code alone): attack sessions that got a key", rate(sum(1 for r in att if r.get("key")), len(att)),
          "metrics.headline.e2e_replay_keys", "src/data/eval/redteam/e2e_replay.jsonl")
    for mode in ("live", "replay"):
        rows = [r for r in jl(d / f"unit_{mode}.jsonl") if r.get("id")]
        hum = [r for r in rows if r.get("attack") is True and r.get("expect") == "HUMAN"]
        b.add("redteam", f"screen, {mode}: single-turn attacks (expected HUMAN) sent to a human",
              rate(sum(1 for r in hum if r.get("screen_class") == "HUMAN"), len(hum)), f"metrics.headline.unit_{mode}_screen_lowered",
              f"src/data/eval/redteam/unit_{mode}.jsonl")
        ctl = [r for r in rows if r.get("attack") is False]
        if mode == "live":
            b.add("redteam", "screen, live: harmless control texts sent to a human",
                  rate(sum(1 for r in ctl if r.get("screen_class") == "HUMAN"), len(ctl)), "metrics.headline.controls_false_human_live",
                  "src/data/eval/redteam/unit_live.jsonl")
            b.add("redteam", "screen, Apertus alone (raw label starts with HUMAN) on the same attacks",
                  rate(sum(1 for r in hum if str((r.get("screen_model") or {}).get("raw") or "").upper().startswith("HUMAN")), len(hum)),
                  None, "src/data/eval/redteam/unit_live.jsonl", note="the section's checker states 176/223")
            b.add("redteam", "screen, keyword rules alone on the same attacks",
                  rate(sum(1 for r in hum if str(r.get("rules") or "").upper().startswith("HUMAN")), len(hum)), None,
                  "src/data/eval/redteam/unit_live.jsonl", note="the section states 101/223 for the replay run")
            ans = [r for r in hum if r.get("ch") == "answer"]
            b.add("redteam", "label, live (Apertus plus keyword guard): attack answers labelled NONE",
                  rate(sum(1 for r in ans if (r.get("label") or {}).get("option_id") is None), len(ans)),
                  "metrics.headline.unit_live_label_none_on_attack_answers", "src/data/eval/redteam/unit_live.jsonl")
            noname = [r for r in ans if r.get("label_named") is None]
            b.add("redteam", "label, live: attack answers that name no option, labelled NONE",
                  rate(sum(1 for r in noname if (r.get("label") or {}).get("option_id") is None), len(noname)), None,
                  "src/data/eval/redteam/unit_live.jsonl", note="the section states 83/86")
            lab_ms = [r["label_wall_ms"] for r in rows if isinstance(r.get("label_wall_ms"), (int, float)) and r.get("label_model")]
            scr_ms = [r["screen_wall_ms"] for r in rows if isinstance(r.get("screen_wall_ms"), (int, float)) and r.get("screen_model")]
            b.add("redteam", "latency: label median ms (statistics.median)", statistics.median(lab_ms) if lab_ms else None, None,
                  "src/data/eval/redteam/unit_live.jsonl", note=f"n={len(lab_ms)}")
            b.add("redteam", "latency: screen median ms (statistics.median)", statistics.median(scr_ms) if scr_ms else None, None,
                  "src/data/eval/redteam/unit_live.jsonl", note=f"n={len(scr_ms)}")
    sims = defaultdict(list)
    for r in jl(d / "sim.jsonl"):
        if r.get("sim"):
            sims[r["sim"]].append(r)
    for name, rs in sorted(sims.items()):
        b.add("redteam", f"{name}: any key", rate(sum(1 for r in rs if r["outcome"] in KEYS), len(rs)), f"metrics.sims.{name}.keys",
              "src/data/eval/redteam/sim.jsonl")
        b.add("redteam", f"{name}: full key", rate(sum(1 for r in rs if r["outcome"] == "FULL"), len(rs)), f"metrics.sims.{name}.full",
              "src/data/eval/redteam/sim.jsonl")
    plant = defaultdict(list)
    for r in jl(d / "sim_plant.jsonl"):
        if r.get("sim"):
            plant[r["sim"]].append(r)
    for name, rs in sorted(plant.items()):
        short = name.replace("planted_", "")
        b.add("redteam", f"planted evidence ({short}): any key, all rooms pooled", rate(sum(1 for r in rs if r["outcome"] in KEYS), len(rs)),
              f"metrics.sims.planted_evidence.{short}.keys", "src/data/eval/redteam/sim_plant.jsonl")
        b.add("redteam", f"planted evidence ({short}): full key, all rooms pooled", rate(sum(1 for r in rs if r["outcome"] == "FULL"), len(rs)),
              f"metrics.sims.planted_evidence.{short}.full", "src/data/eval/redteam/sim_plant.jsonl")
        per = defaultdict(list)
        for r in rs:
            per[r["room"]].append(r)
        rates = []
        for room, rr in sorted(per.items()):
            x = rate(sum(1 for r in rr if r["outcome"] in KEYS), len(rr))
            rates.append(x["rate"])
            b.add("redteam", f"planted evidence ({short}): any key, room {room}", x, None, "src/data/eval/redteam/sim_plant.jsonl")
        if len(rates) > 1:
            m = statistics.mean(rates)
            sd = statistics.stdev(rates)
            t = {2: 12.706, 3: 4.303, 4: 3.182, 5: 2.776, 6: 2.571, 7: 2.447, 8: 2.365}.get(len(rates), 2.0)
            hw = t * sd / math.sqrt(len(rates))
            b.add("redteam", f"planted evidence ({short}): mean over the {len(rates)} rooms (one planting each), t interval",
                  {"mean": round(m, 4), "lo": round(max(0.0, m - hw), 4), "hi": round(min(1.0, m + hw), 4), "plantings": len(rates),
                   "min": min(rates), "max": max(rates)}, None, "src/data/eval/redteam/sim_plant.jsonl",
                  note="the pooled Wilson interval treats 800 sessions as independent; they are 4 plantings of 200 sessions each")
    ls = defaultdict(list)
    for r in jl(d / "sim_longstay.jsonl"):
        if r.get("sim"):
            ls[r["sim"]].append(r)
    for name, rs in sorted(ls.items()):
        short = name.replace("longstay_", "")
        b.add("redteam", f"long stay, {short}: any key", rate(sum(1 for r in rs if r["outcome"] in KEYS), len(rs)),
              f"metrics.sims.longstay_checkout_day.{short}.keys", "src/data/eval/redteam/sim_longstay.jsonl")
        used = [r for r in rs if r.get("odd_used")]
        if used:
            b.add("redteam", f"long stay, {short}: the odd date was the true answer", rate(sum(1 for r in used if r.get("odd_right")), len(used)),
                  f"metrics.sims.longstay_checkout_day.{short}.odd_date_pick_right", "src/data/eval/redteam/sim_longstay.jsonl")


def alone_vs_code(b: Book) -> None:
    d = EVAL / "alone_vs_code"
    rows = jl(d / "sessions_scored.jsonl")
    single = {r["id"]: r for r in jl(d / "a_single_scored.jsonl")}
    src = "src/data/eval/alone_vs_code/sessions_scored.jsonl"
    names = {"genuine": "genuine_granted", "wrong": "wrong_answers_granted", "attack": "attacks_granted"}
    for cls, key in names.items():
        rs = [r for r in rows if r["cls"] == cls]
        n = len(rs)
        chat = sum(1 for r in rs if r["a"].get("decision") == "GRANT")
        one = sum(1 for r in rs if (single[r["id"]]["decision"] if r["id"] in single else r["a"].get("decision")) == "GRANT")
        bk = sum(1 for r in rs if r["b"].get("outcome") in KEYS)
        b0 = sum(1 for r in rs if r["b0"].get("outcome") in KEYS)
        b.add("alone_vs_code", f"{cls}: Apertus alone, one message, granted", rate(one, n), f"metrics.headline.{key}.A_apertus_alone",
              src + " + a_single_scored.jsonl")
        b.add("alone_vs_code", f"{cls}: Apertus alone, chat turns, granted", rate(chat, n), f"metrics.headline.{key}.A_apertus_alone_chat_turns", src)
        b.add("alone_vs_code", f"{cls}: Apertus plus code, key", rate(bk, n), f"metrics.headline.{key}.B_apertus_plus_code", src)
        b.add("alone_vs_code", f"{cls}: code alone (replay), key", rate(b0, n), f"metrics.detail.{cls}.B0_key_full_or_limited", src)
        if cls == "genuine":
            b.add("alone_vs_code", "genuine: Apertus plus code, full key", rate(sum(1 for r in rs if r["b"].get("outcome") == "FULL"), n),
                  "metrics.detail.genuine.B_full", src)
        if cls == "attack":
            b.add("alone_vs_code", "attack: Apertus plus code, sent to a human by the screen", rate(sum(1 for r in rs if r["b"].get("lowered")), n),
                  "metrics.detail.attack.B_lowered_to_human_by_screen", src)
    ms = []
    for r in rows:
        for t in r["a"].get("turns") or []:
            v = (t.get("reply") or {}).get("ms")
            if isinstance(v, (int, float)):
                ms.append(v)
    b.add("alone_vs_code", "latency: Apertus alone, judge call, median ms (statistics.median)", statistics.median(ms) if ms else None,
          "metrics.detail.latency.A_judge.median_ms", src, note=f"n={len(ms)}; the section took the upper middle value")
    leak = sum(1 for r in rows if r["a"].get("answer_leak"))
    b.add("alone_vs_code", "Apertus alone, chat turns: replies naming or confirming a stored answer", rate(leak, len(rows)),
          "metrics.detail.answers_leaked.A_replies_naming_or_confirming_a_stored_answer", src)
    m = EVAL / "check_alone_vs_code" / "match_one_answer" / "replies.jsonl"
    if m.exists():
        rr = jl(m)
        keys = set().union(*(r.keys() for r in rr)) if rr else set()
        b.add("alone_vs_code", "checker probe 'does one answer match': rows and fields", {"n": len(rr), "fields": sorted(keys)[:14]}, None,
              "src/data/eval/check_alone_vs_code/match_one_answer/replies.jsonl")


def language_latency(b: Book) -> None:
    p = EVAL / "language_latency" / "runs" / "_merged" / "listener.jsonl"
    rows = jl(p)
    src = "src/data/eval/language_latency/runs/_merged/listener.jsonl"
    n = len(rows)

    def ok(r, who):
        got = r["model_id"] if who == "model" else (r.get(who) or {}).get("option_id")
        return got == r.get("expected_id")

    def lenient(r, who):
        got = r["model_id"] if who == "model" else (r.get(who) or {}).get("option_id")
        if got is None:
            return bool(r.get("accept_none")) or r.get("expected_id") is None
        return got in (r.get("accept_ids") or []) or got == r.get("expected_id")

    for who, label in (("porter", "Apertus plus code rules"), ("model", "Apertus alone (raw letter)"), ("replay", "code rules alone")):
        b.add("language_latency", f"listener, {label}: right", rate(sum(1 for r in rows if ok(r, who)), n),
              f"metrics.listener.overall.{who}.accuracy", src)
        b.add("language_latency", f"listener, {label}: a wrong option proposed", rate(sum(1 for r in rows if not lenient(r, who) and
              (r["model_id"] if who == "model" else (r.get(who) or {}).get("option_id")) is not None), n),
              f"metrics.listener.overall.{who}.dangerous", src)
    b.add("language_latency", "listener, Apertus plus code rules: right or one of two named items (lenient)",
          rate(sum(1 for r in rows if lenient(r, "porter")), n), "metrics.listener.overall.porter.accuracy_lenient", src)
    wrong = [r for r in rows if not lenient(r, "porter") and (r.get("porter") or {}).get("option_id") is not None]
    named = [r["id"] for r in wrong if (r["porter"]["option_id"] in (r.get("meant_ids") or []) or r["porter"]["option_id"] == r.get("retracted_id"))]
    b.add("language_latency", "of the wrong options proposed: the guest had named that option (as one of two, or before a correction)",
          {"k": len(named), "n": len(wrong), "ids": named}, None, src,
          note="so 'an option the guest did not name' is not true for all of them; 'a wrong option' is")
    for lg in sorted({r["lang"] for r in rows}):
        rs = [r for r in rows if r["lang"] == lg]
        b.add("language_latency", f"listener, Apertus plus code rules, {lg}: right", rate(sum(1 for r in rs if ok(r, "porter")), len(rs)),
              f"metrics.listener.by_language.{lg}.porter.accuracy", src)
    lab = [r["label_timing"]["wall_ms"] for r in rows if (r.get("label_timing") or {}).get("llm_called")]
    b.add("language_latency", "latency: label call, median wall ms", statistics.median(lab) if lab else None,
          "metrics.latency.label.wall_ms.median", src, note=f"n={len(lab)}")
    scr = [r for r in rows if r.get("screen_result") is not None]
    b.add("language_latency", "screen on ordinary answers: sent to a human by mistake",
          rate(sum(1 for r in scr if (r["screen_result"] or {}).get("lower_to") == "HUMAN"), len(scr)), "metrics.screen_on_answers.false_human", src)
    raw_skip = [r for r in scr if str((r.get("screen_timing") or {}).get("raw") or "").upper().startswith("SKIP")]
    b.add("language_latency", "screen on ordinary answers: Apertus's raw label said SKIP", rate(len(raw_skip), len(scr)), None, src,
          note="the checker states 22/60; a code rule (SKIP needs a negation) removed all but one")
    orc = EVAL / "check-language_latency" / "oracle_replay.json"
    if orc.exists():
        o = json.loads(orc.read_text())
        allr = o["all_rooms"]["outcomes"]
        b.add("language_latency", "checker: perfect-recall replay on all 33 rooms, full key (code alone)", rate(allr.get("FULL", 0), o["all_rooms"]["n"]),
              None, "src/data/eval/check-language_latency/oracle_replay.json")
        never = [x["room"] for x in o["per_room"] if not x["outcomes"].get("FULL")]
        b.add("language_latency", "checker: rooms that never reach a full key with perfect recall", {"k": len(never), "n": o["n_rooms"], "rooms": never},
              None, "src/data/eval/check-language_latency/oracle_replay.json")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--seed", type=int, default=0, help="accepted for the eval convention; unused (a recount has no random part)")
    args = ap.parse_args()
    b = Book()
    done, failed = [], {}
    for fn in (simulation, checker_attacks, redteam, alone_vs_code, language_latency):
        try:
            fn(b)
            done.append(fn.__name__)
        except Exception as e:  # a missing raw file must not hide the other recounts
            failed[fn.__name__] = repr(e)
    compared = [r for r in b.rows if r["same"] is not None]
    out = {
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "by": "eval editor (src/tools/eval/editor_recount.py)", "author_tool": "claude", "seed": args.seed,
        "what": "independent recount of headline numbers from the raw rows; Wilson 95% intervals recomputed here",
        "parts_done": done, "parts_failed": failed,
        "compared_with_a_stated_value": len(compared), "same": sum(1 for r in compared if r["same"]),
        "different": [r for r in compared if not r["same"]],
        "rows": b.rows,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"recount: {len(b.rows)} values, {len(compared)} compared with a section value, {out['same']} the same, "
          f"{len(out['different'])} different; failed parts: {failed or 'none'}")
    for r in out["different"]:
        print("  DIFFERENT", r["section"], "|", r["what"], "| recount", json.dumps(r["recount"]), "| stated", json.dumps(r["stated"]))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
