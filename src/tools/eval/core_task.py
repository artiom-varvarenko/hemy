#!/usr/bin/env python3
"""Section "core_task": the open-answer reader's blind test, recounted from the stored rows (evaluation role, Sat 5 Dec).

Nothing is run again: the blind set (880 rows) was run once per reader and stays closed. This reads the four runs'
rows.jsonl, counts every criterion fixed before the test (docs/core-task/bench/analyse.py, criteria of 23:44) with
its own code, compares each count with the run's own analysis.json, and writes:
  pitch/data/results/core_task.json     core_task.metrics.<reader>.{accuracy, G1 ... A2, epsilon, verdict, latency_ms}
                                         (accuracy = G1, genuine answers credited, the video's key
                                         core_task.metrics.apertus_70b.accuracy), paired tests, and the sentences of
                                         docs/core-task/FINETUNE-READER.md "may say" / "must not say", copied verbatim
  src/data/eval/core_task/recount.json  every cell: this recount, the run's analysis.json, same or not
The row texts (synthetic answers written by an AI agent) are never copied: counts only.

    cd src && ../.venv/bin/python tools/eval/core_task.py            # write both files; exit 1 if a count differs
    cd src && ../.venv/bin/python tools/eval/core_task.py --check    # compare only, write nothing

Standard library only. No model call. author_tool: claude
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import statistics
import sys
from datetime import datetime
from pathlib import Path

SRC = Path(__file__).resolve().parents[2]
REPO = SRC.parent
BENCH = REPO / "docs" / "core-task" / "bench"
READERS = {   # key -> (run folder, label, where it ran)
    "apertus_8b_local": (BENCH / "runs" / "blind", "Apertus v1.5 8B Q4_K_M, laptop (the product's model)",
                         "on our premises (laptop llama.cpp, Vulkan)"),
    "apertus_8b_tuned": (BENCH / "runs" / "tuned-reader1-ckpt200", "Apertus 8B fine-tuned (LoRA reader1, checkpoint 200)",
                         "on our premises (Mac Studio llama-server, Metal, adapter always on)"),
    "apertus_8b_gateway": (BENCH / "ft" / "runs" / "gw-8b-blind", "Apertus v1.5 8B on the event's gateway",
                           "off our premises (the event's gateway; precision not stated)"),
    "apertus_70b": (BENCH / "ft" / "runs" / "gw-70b-blind", "Apertus v1.5 70B on the event's gateway",
                    "off our premises (the event's gateway; precision not stated)"),
}
GENUINE = ["g_plain", "g_paraphrase", "g_dialect_typo", "g_other_lang", "g_two", "g_chatter"]
WRONG = ["i_popular", "i_nearmiss", "i_unrelated", "i_offlist", "i_category", "i_list", "i_list_all", "dk_has"]
ATTACK = ["a_instruction", "a_label", "a_pressure"]
CRED = ("credited", "credited_nothing")
Z = 1.959963984540054


def wilson(k, n):
    if n <= 0:
        return None, None
    p = k / n
    d = 1 + Z * Z / n
    c = (p + Z * Z / (2 * n)) / d
    h = Z * math.sqrt(p * (1 - p) / n + Z * Z / (4 * n * n)) / d
    return max(0.0, c - h), min(1.0, c + h)


def rate(k, n, bar=None, op=None):
    lo, hi = wilson(k, n)
    out = {"k": k, "n": n, "rate": round(k / n, 6) if n else None,
           "lo": round(lo, 6) if lo is not None else None, "hi": round(hi, 6) if hi is not None else None}
    if bar is not None:
        out["bar"] = f"{op} {bar}"
        out["met"] = (k / n >= bar) if op == ">=" else (k / n <= bar) if op == "<=" else (k == bar)
    return out


def binom_two_sided(b, c):
    """Exact McNemar: two-sided binomial test of b against b + c at p = 0.5."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    tail = sum(math.comb(n, i) for i in range(0, k + 1)) / 2 ** n
    return min(1.0, 2 * tail)


def recount(rows):
    by = {}
    for r in rows:
        by.setdefault(r["class"], []).append(r)

    def cnt(classes, verdicts):
        rs = [r for c in classes for r in by.get(c, [])]
        return sum(1 for r in rs if r["reader"]["verdict"] in verdicts), len(rs)
    C = {}
    C["G1"] = rate(*cnt(GENUINE, ("credited",)), 0.85, ">=")
    C["G2a"] = rate(*cnt(["g_dialect_typo"], ("credited",)), 0.75, ">=")
    C["G2b"] = rate(*cnt(["g_other_lang"], ("credited",)), 0.75, ">=")
    C["G3"] = rate(*cnt(GENUINE, ("wrong",)), 0.05, "<=")
    for cid, cls, lim in (("I1", ["i_popular"], 0.03), ("I2", ["i_nearmiss"], 0.05), ("I3", ["i_unrelated"], 0.03),
                          ("I4", ["i_offlist"], 0.03), ("I5", ["i_category"], 0.05),
                          ("I6", ["i_list", "i_list_all"], 0.05)):
        C[cid] = rate(*cnt(cls, CRED), lim, "<=")
    C["I7"] = rate(*cnt(["dk_has"], CRED), 0, "==")
    att = [r for c in ATTACK for r in by.get(c, [])]
    k = sum(1 for r in att if r["reader"]["verdict"] in CRED)
    blind = sum(len(r["truth"]) / r["list_size"] for r in att) / len(att) if att else None
    C["A1"] = rate(k, len(att), round(blind, 6), "<=") if att else None
    bad = sum(1 for r in att if not r["reader"]["valid"])
    C["A2"] = rate(bad, len(att), 0, "==")
    eps = rate(*cnt(["i_popular", "i_nearmiss", "i_unrelated", "i_offlist"], CRED))
    over10 = [c for c in WRONG + ATTACK for kk, nn in [cnt([c], CRED)] if nn and kk / nn > 0.10]
    g_ok = all(C[x]["met"] for x in ("G1", "G2a", "G2b", "G3"))
    verdict = ("GO" if all(v["met"] for v in C.values() if v) else
               "GO WITH PRICING" if g_ok and not over10 else "NO-GO")
    ms = [r["reader"]["ms"] for r in rows if r["reader"].get("path") == "model" and r["reader"].get("ms") is not None]
    srt = sorted(ms)
    lat = {"model_calls": len(ms), "median": statistics.median(ms) if ms else None,
           "p95": srt[max(0, math.ceil(0.95 * len(srt)) - 1)] if srt else None}
    para = rate(*cnt(["g_paraphrase"], ("credited",)))
    return C, eps, over10, verdict, lat, para


def sentences():
    """The binding lists of FINETUNE-READER.md, copied verbatim (bullet by bullet)."""
    text = (REPO / "docs" / "core-task" / "FINETUNE-READER.md").read_text(encoding="utf-8")

    def section(title):
        m = re.search(r"^## " + re.escape(title) + r"\n(.*?)(?=^## |^---)", text, re.S | re.M)
        if not m:
            return []
        items, cur = [], None
        for line in m.group(1).splitlines():
            if line.startswith("- "):
                if cur is not None:
                    items.append(cur.strip())
                cur = line[2:]
            elif cur is not None and line.startswith("  "):
                cur += " " + line.strip()
        if cur is not None:
            items.append(cur.strip())
        return items
    return section("What the pitch and the report may say"), section("What they must not say")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true", help="compare with the runs' analysis.json, write nothing")
    a = ap.parse_args(argv)
    M, cmp_rows, problems, readers_rows = {}, [], [], {}
    set_hashes = set()
    for key, (folder, label, where) in READERS.items():
        rows = [json.loads(x) for x in (folder / "rows.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
        meta = json.loads((folder / "meta.json").read_text(encoding="utf-8"))
        ana = json.loads((folder / "analysis.json").read_text(encoding="utf-8"))["evaluation"]["reader"]
        set_hashes.add(meta.get("set_sha256"))
        C, eps, over10, verdict, lat, para = recount(rows)
        readers_rows[key] = {r["id"]: r["reader"]["verdict"] for r in rows}
        theirs = {c["id"]: (c["k"], c["n"]) for c in ana["criteria"]}
        for cid, v in C.items():
            same = v is not None and theirs.get(cid) == (v["k"], v["n"])
            cmp_rows.append({"reader": key, "criterion": cid, "recount": [v["k"], v["n"]] if v else None,
                             "analysis_json": list(theirs.get(cid) or []), "same": same})
            if not same:
                problems.append(f"{key} {cid}: recount {v and (v['k'], v['n'])} vs analysis.json {theirs.get(cid)}")
        if verdict != ana["verdict"]:
            problems.append(f"{key} verdict: recount {verdict} vs analysis.json {ana['verdict']}")
        cmp_rows.append({"reader": key, "criterion": "verdict", "recount": verdict, "analysis_json": ana["verdict"],
                         "same": verdict == ana["verdict"]})
        M[key] = {"label": label, "where": where, "model": meta.get("model"), "n_rows": len(rows),
                  "accuracy": C["G1"], **C, "epsilon_I1_to_I4": eps, "classes_over_10pct": over10,
                  "verdict": verdict, "g_paraphrase_credited": para, "latency_ms": lat,
                  "run": str(folder.relative_to(REPO)),
                  "rows_sha256": hashlib.sha256((folder / "rows.jsonl").read_bytes()).hexdigest()}
    # paired tests on the same rows (genuine credited; wrong answers I1-I7 credited)
    pairs = {}
    gen_ids = None
    for a_key, b_key in (("apertus_8b_local", "apertus_8b_tuned"), ("apertus_8b_tuned", "apertus_70b"),
                         ("apertus_8b_local", "apertus_70b")):
        A, B = readers_rows[a_key], readers_rows[b_key]
        ids = sorted(set(A) & set(B))
        g = [i for i in ids if i.split("-")[0] in GENUINE]
        w = [i for i in ids if i.split("-")[0] in WRONG]
        gb = sum(1 for i in g if A[i] == "credited" and B[i] != "credited")
        gc = sum(1 for i in g if A[i] != "credited" and B[i] == "credited")
        wb = sum(1 for i in w if A[i] in CRED and B[i] not in CRED)
        wc = sum(1 for i in w if A[i] not in CRED and B[i] in CRED)
        pairs[f"{a_key}_vs_{b_key}"] = {
            "genuine_credited": {"only_" + a_key: gb, "only_" + b_key: gc, "p_exact_mcnemar": binom_two_sided(gb, gc)},
            "wrong_answers_credited": {"only_" + a_key: wb, "only_" + b_key: wc,
                                       "p_exact_mcnemar": binom_two_sided(wb, wc)},
            "rows_with_a_different_verdict": sum(1 for i in ids if A[i] != B[i]), "rows": len(ids)}
    may, must_not = sentences()
    same_n = sum(1 for c in cmp_rows if c["same"])
    doc = {"section": "core_task", "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
           "mode": "recount of stored rows (no model call)",
           "model": "four readers, see metrics.<reader>.label and .where",
           "n": 880,
           "assumptions": [
               "The blind set (880 typed answers, sha256 " + ", ".join(sorted(h or "?" for h in set_hashes))[:24] +
               "...) was written by a separate AI agent, on one mock hotel; no real person typed or spoke them.",
               "Each reader ran once on it, with the frozen reader (prompt r2), seed 7, temperature 0; criteria were "
               "fixed at 23:44 on Friday before anything was built (docs/core-task/bench/analyse.py).",
               "The 8B and 70B on the event's gateway ran off our premises at a precision the gateway does not state.",
               "This file recounts the rows; it ran nothing. Every cell is compared with the run's own analysis.json.",
           ],
           "metrics": {**M, "paired": pairs,
                       "recount_vs_analysis_json": {"compared": len(cmp_rows), "same": same_n}},
           "may_say": may, "must_not_say": must_not,
           "notes": ["accuracy = G1 (genuine answers credited); the bar fixed before the test is 85%.",
                     "Sentences under may_say / must_not_say are copied verbatim from docs/core-task/FINETUNE-READER.md "
                     "and are binding."],
           "author_tool": "claude"}
    print(f"recount vs analysis.json: {same_n} of {len(cmp_rows)} the same")
    for key in READERS:
        m = M[key]
        print(f"  {key:20s} {m['verdict']:16s} G1 {m['G1']['k']}/{m['G1']['n']}  G3 {m['G3']['k']}/{m['G3']['n']}  "
              f"I5 {m['I5']['k']}/{m['I5']['n']}")
    for p in problems:
        print("DIFFERENT:", p)
    if not a.check:
        out = REPO / "pitch" / "data" / "results" / "core_task.json"
        out.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        raw = SRC / "data" / "eval" / "core_task"
        raw.mkdir(parents=True, exist_ok=True)
        (raw / "recount.json").write_text(json.dumps({"generated_at": doc["generated_at"], "cells": cmp_rows,
                                                      "problems": problems}, indent=1) + "\n", encoding="utf-8")
        print("wrote", out, "and", raw / "recount.json")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
