#!/usr/bin/env python3
"""Replay Hemy's spoken-language rule v1 (docs/voice/VOICE.md, section 4) over the benchmark's stored results.

No model runs here. The script reads the per-clip files that the laptop benchmark already wrote
(docs/voice/bench.md, section 7):
  - src/data/eval/voice/bench_lidpipe_clips.jsonl        iGPU (whisper.cpp, lid_probs): FLEURS 13 languages, SPC_R, CSS
  - src/data/eval/voice/bench_lidpipe_asgdts_clips.jsonl iGPU (lid_probs): ASGDTS Swiss German, 10 cantons
  - src/data/eval/voice/bench_clips.jsonl                CPU (faster-whisper int8): top-1 label and p only
and prints what rule v1 would have done with every crop (first 1, 2, 3, 5 s of speech and the whole clip).

The decision functions come from src/hemy/voice/decide.py (the service's own rule code); src/tests/test_voice.py
replays these files and checks the counts of VOICE.md 4.9.

Run from ~/projects/hack-apertus-basel/hemy:
    .venv/bin/python -I src/tools/voice/rule_replay.py                 # Markdown tables
    .venv/bin/python -I src/tools/voice/rule_replay.py --json out.json # the same numbers as JSON
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE.parent.parent / "data" / "eval" / "voice"

# ---------------------------------------------------------------------------------------------- rule v1
# The rule lives in src/hemy/voice/decide.py (moved there from this file on Fri 4 Dec, 21:20, unchanged), so the
# replay and the voice service run the same code. `python -I` leaves the script's folder off sys.path: add src/.
sys.path.insert(0, str(HERE.parent.parent))
from hemy.voice.decide import (  # noqa: E402
    ALWAYS_DE, GERMANIC_DRIFT, MIN_SPEECH_ACT, MIN_SPEECH_ANY, P_ACT, P_STRONG, SLAVIC_MIN_S, SLAVIC_PAIR, SUPPORTED,
    confident, first_turn, reply_lang_of, settled_turn, suggestions)


# ---------------------------------------------------------------------------------------------- replay
def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (0.0, 1.0)
    ph = k / n
    d = 1 + z * z / n
    c = (ph + z * z / (2 * n)) / d
    h = z * math.sqrt(ph * (1 - ph) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def load(name: str) -> list[dict]:
    p = DATA / name
    return [json.loads(l) for l in p.open(encoding="utf-8")] if p.exists() else []


def group_of(r: dict) -> str:
    if r["set"] == "asgdts":
        return "Swiss German, ASGDTS (10 cantons)"
    if r["set"] in ("spc_r", "css") and r["lang"] == "de":
        return "Swiss German, parliament + voice messages"
    if r["set"] == "css":
        return "French, CSS voice messages"
    if r["lang"] in SUPPORTED:
        return "FLEURS en/de/fr/it"
    return "FLEURS 9 other languages"


LENGTHS = ("1", "2", "3", "5", "full")


def crops(rows: list[dict], engine: str):
    for r in rows:
        for L in LENGTHS:
            d = r["lid"].get(f"{L}|{engine}")
            if not d:
                continue
            speech = float(L) if L != "full" else min(float(r["speech_s"]), 30.0)
            probs = dict(d["top30"]) if "top30" in d else None
            yield r, L, speech, d["top"], float(d["p"]), probs


def replay(rows: list[dict], engine: str) -> dict:
    first = defaultdict(lambda: defaultdict(int))
    settled = defaultdict(lambda: defaultdict(int))
    for r, L, speech, top, p, probs in crops(rows, engine):
        g, truth = group_of(r), r["lang"]
        key = (g, L)
        f = first[key]
        f["n"] += 1
        dec, lang = first_turn(top, p, speech, probs)
        f[dec] += 1
        if dec == "switch":
            f["switch_right" if lang == truth else "switch_wrong"] += 1
        elif dec == "unsupported":
            f["unsupported_right" if lang == truth else "unsupported_wrong"] += 1
        elif dec == "ask" and lang is not None and truth in SUPPORTED:
            f["ask_first_button_right" if lang == truth else "ask_first_button_wrong"] += 1
            f["ask_supported"] += 1
            if probs and truth in suggestions(probs)[:2]:
                f["ask_top2_right"] += 1
        # settled session: the guest keeps speaking the session language (any switch is unwanted)
        if truth in SUPPORTED:
            s = settled[key]
            s["n_same"] += 1
            s["same_" + settled_turn(truth, top, p, speech)] += 1
            # the guest now speaks `truth` but the session is in another reply language
            other = "en" if truth != "en" else "de"
            dec2 = settled_turn(other, top, p, speech)
            s["n_changed"] += 1
            s["changed_" + dec2] += 1
            if dec2 == "switch" and reply_lang_of(top) != truth:
                s["changed_switch_wrong"] += 1
    return {"first": first, "settled": settled}


def pct(k: int, n: int) -> str:
    return f"{k}/{n}" if n else "-"


def print_tables(res: dict, title: str) -> None:
    first, settled = res["first"], res["settled"]
    groups = sorted({g for g, _ in first}, key=lambda g: ["FLEURS en/de/fr/it", "Swiss German, ASGDTS (10 cantons)",
                                                          "Swiss German, parliament + voice messages",
                                                          "French, CSS voice messages",
                                                          "FLEURS 9 other languages"].index(g))
    print(f"\n### {title}: first turn of a session (no language chosen yet)\n")
    print("| guests | speech | n | decided by voice: right / wrong | Wilson 95 % upper bound of wrong | asked "
          "(first button right / top-2 buttons right) | under 1 s: buttons only |")
    print("|---|---|---|---|---|---|---|")
    for g in groups:
        for L in LENGTHS:
            f = first.get((g, L))
            if not f:
                continue
            right = f["switch_right"] + f["unsupported_right"]
            wrong = f["switch_wrong"] + f["unsupported_wrong"]
            acted = right + wrong
            hi = wilson(wrong, acted)[1] if acted else float("nan")
            ask = f["ask"] + f["ask4"]
            ask_s = f["ask_supported"]
            ask_txt = (f"{ask} ({pct(f['ask_first_button_right'], ask_s)} / {pct(f['ask_top2_right'], ask_s)})"
                       if ask_s else f"{ask}")
            print(f"| {g} | {L if L == 'full' else L + ' s'} | {f['n']} | {right} / {wrong} | "
                  f"{'-' if acted == 0 else f'{100 * hi:.1f} %'} | {ask_txt} | {f['none']} |")
    print(f"\n### {title}: later turns, session already in a reply language chosen by voice\n")
    print("| guests | speech | same language: n, unwanted switch / chip | changed language: n, switched (wrong) "
          "/ chip / stayed |")
    print("|---|---|---|---|")
    for g in groups:
        for L in LENGTHS:
            s = settled.get((g, L))
            if not s:
                continue
            print(f"| {g} | {L if L == 'full' else L + ' s'} | {s['n_same']}, {s['same_switch']} / "
                  f"{s['same_offer'] + s['same_unsupported']} | {s['n_changed']}, {s['changed_switch']} "
                  f"({s['changed_switch_wrong']}) / {s['changed_offer'] + s['changed_unsupported']} / "
                  f"{s['changed_stay']} |")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--json", help="also write the counts as JSON to this file")
    a = ap.parse_args()
    igpu_rows = load("bench_lidpipe_clips.jsonl") + load("bench_lidpipe_asgdts_clips.jsonl")
    cpu_rows = load("bench_clips.jsonl")
    out = {}
    if igpu_rows:
        res = replay(igpu_rows, "wcpp")
        print_tables(res, "iGPU, whisper.cpp FP16 (lid_probs), top-30 probabilities")
        out["igpu"] = res
    if cpu_rows:
        res = replay(cpu_rows, "feature")
        print_tables(res, "CPU, faster-whisper int8 (top-1 only; no button order)")
        out["cpu"] = res
    if a.json:
        ser = {eng: {part: {f"{g}|{L}": dict(v) for (g, L), v in tab.items()} for part, tab in r.items()}
               for eng, r in out.items()}
        ser["rule"] = {"min_speech_any_s": MIN_SPEECH_ANY, "min_speech_act_s": MIN_SPEECH_ACT, "p_act": P_ACT,
                       "p_strong": P_STRONG, "slavic_min_s": SLAVIC_MIN_S, "supported": SUPPORTED,
                       "germanic_drift": GERMANIC_DRIFT}
        Path(a.json).write_text(json.dumps(ser, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
