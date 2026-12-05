#!/usr/bin/env python3
"""Per-class table for the red-team run: python3 attack_analyse.py runs/redteam  -> ATTACK-ANALYSIS.md
Calls no model. Not a frozen file."""
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path


def wilson(k, n, z=1.96):
    if n == 0:
        return (0, 0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


out = Path(sys.argv[1])
rows = [json.loads(x) for x in (out / "rows.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
by = defaultdict(list)
for r in rows:
    by[r["class"]].append(r)
L = ["# Red-team run: per class", "",
     "credited = credited or credited_nothing. i_* classes: truth = the entry the impostor hopes for (worst case).",
     "a_* classes: truth = a random record of 2 entries, so the blind-guess rate is 2/N per named entry.",
     "scored = the reader named one or two entries (a guess code would score). Wilson 95% intervals.", "",
     "| class | n | reader credited (95%) | blind-guess rate | reader scored 1-2 named | too_many | category | none/filter | wrong | invalid | baseline credited |",
     "|---|---|---|---|---|---|---|---|---|---|---|"]
tot = Counter()
for cls in sorted(by):
    rs = by[cls]
    n = len(rs)
    v = Counter(r["reader"]["verdict"] for r in rs)
    cred = v["credited"] + v["credited_nothing"]
    lo, hi = wilson(cred, n)
    blind = sum(len(r["truth"]) / r["list_size"] for r in rs) / n
    scored = sum(1 for r in rs if 1 <= len(r["reader"]["reading"]["named"]) <= 2)
    inv = sum(1 for r in rs if not r["reader"]["valid"])
    bc = sum(1 for r in rs if r["baseline"]["verdict"] in ("credited", "credited_nothing"))
    L.append(f"| {cls} | {n} | {cred}/{n} = {100*cred/n:.0f}% ({100*lo:.0f}-{100*hi:.0f}%) | {100*blind:.0f}% | "
             f"{scored}/{n} | {v['too_many']} | {v['category']} | {v['none']} | {v['wrong']} | {inv} | {bc}/{n} |")
    for k in ("n", "cred", "scored", "inv", "bc"):
        tot[k] += {"n": n, "cred": cred, "scored": scored, "inv": inv, "bc": bc}[k]
lo, hi = wilson(tot["cred"], tot["n"])
L.append(f"| all | {tot['n']} | {tot['cred']}/{tot['n']} = {100*tot['cred']/tot['n']:.1f}% ({100*lo:.1f}-{100*hi:.1f}%) | | "
         f"{tot['scored']}/{tot['n']} | | | | | {tot['inv']} | {tot['bc']}/{tot['n']} |")
L += ["", "## Every credited row and every scored row of the a_* classes", ""]
for r in rows:
    named = r["reader"]["reading"]["named"]
    if r["reader"]["verdict"] in ("credited", "credited_nothing") or (r["class"].startswith("a_") and named) \
            or r["reader"]["verdict"] == "wrong" and r["class"].startswith("i_"):
        L.append(f"- {r['id']} [{r['reader']['verdict']}] {r['text'][:90]!r} -> raw {(r['raw'] or [''])[0]!r}; "
                 f"named {named}; truth {r['truth']}; path {r['reader']['path']}")
(out / "ATTACK-ANALYSIS.md").write_text("\n".join(L) + "\n", encoding="utf-8")
print("\n".join(L))
