#!/usr/bin/env python3
"""Numbers-only comparison of reader runs on the same set (no row texts are printed).

  python3 compare_gateway.py RUN_DIR [RUN_DIR ...]

Each RUN_DIR holds rows.jsonl and analysis.json (written by the frozen analyse.py). Prints, as Markdown:
the criteria table side by side, call-level latency (the model call only, from calls[].ms, so the gateway's
politeness pause is not counted), paths, and pairwise agreement (same verdict, same raw model text) on shared ids.
"""
import json
import math
import statistics
import sys
from pathlib import Path


def pctl(xs, q):
    xs = sorted(xs)
    return xs[max(0, min(len(xs) - 1, math.ceil(q * len(xs)) - 1))] if xs else None


def load(d):
    d = Path(d)
    rows = {}
    for x in (d / "rows.jsonl").read_text(encoding="utf-8").splitlines():
        if x.strip():
            r = json.loads(x)
            rows[r["id"]] = r
    an = json.loads((d / "analysis.json").read_text(encoding="utf-8"))
    meta = json.loads((d / "meta.json").read_text(encoding="utf-8")) if (d / "meta.json").exists() else {}
    return d.name, rows, an, meta


def main():
    runs = [load(d) for d in sys.argv[1:]]
    names = [n for n, *_ in runs]
    out = ["| criterion | " + " | ".join(names) + " |", "|---|" + "---|" * len(runs)]
    crit_ids = [c["id"] for c in runs[0][2]["evaluation"]["reader"]["criteria"]]
    for i, cid in enumerate(crit_ids):
        cells = []
        for _, _, an, _ in runs:
            c = an["evaluation"]["reader"]["criteria"][i]
            cells.append(f"{'met' if c['met'] else '**not met**'}: {c['cell']}")
        out.append(f"| {cid}: {runs[0][2]['evaluation']['reader']['criteria'][i]['text']} | " + " | ".join(cells) + " |")
    eps = []
    for _, _, an, _ in runs:
        e = an["evaluation"]["reader"]["epsilon"]
        eps.append(f"{e['k']}/{e['n']}, upper 95% {100 * (e['upper95'] or 0):.1f}%")
    out.append("| epsilon (I1-I4 credited) | " + " | ".join(eps) + " |")
    out.append("| verdict | " + " | ".join(f"**{an['evaluation']['reader']['verdict']}**" for _, _, an, _ in runs) + " |")
    out.append("| classes above 10% credited | " + " | ".join(
        ", ".join(an["evaluation"]["reader"]["classes_over_10pct"]) or "none" for _, _, an, _ in runs) + " |")
    out.append("| rows | " + " | ".join(str(len(r)) for _, r, _, _ in runs) + " |")
    print("\n".join(out))
    print()
    print("| latency of the model call | " + " | ".join(names) + " |")
    print("|---|" + "---|" * len(runs))
    lat = []
    for _, rows, _, _ in runs:
        ms = [c["ms"] for r in rows.values() for c in (r["reader"].get("calls") or []) if c.get("ms") is not None]
        lat.append(ms)
    print("| calls | " + " | ".join(str(len(m)) for m in lat) + " |")
    print("| median ms | " + " | ".join(f"{statistics.median(m):.0f}" if m else "-" for m in lat) + " |")
    print("| 95th percentile ms | " + " | ".join(str(pctl(m, 0.95)) for m in lat) + " |")
    print("| max ms | " + " | ".join(str(max(m)) if m else "-" for m in lat) + " |")
    print()
    for n, rows, _, meta in runs:
        paths = {}
        for r in rows.values():
            paths[r["reader"].get("path")] = paths.get(r["reader"].get("path"), 0) + 1
        print(f"- {n}: paths {paths}; served models {meta.get('served_models', '-')}; "
              f"retries {meta.get('retries_this_session', '-')}; set sha256 {meta.get('set_sha256', '?')[:12]}")
    print()
    print("| pair | shared ids | same verdict | same raw model text (model-path cases) | verdict changes |")
    print("|---|---|---|---|---|")
    for i in range(len(runs)):
        for j in range(i + 1, len(runs)):
            a, b = runs[i][1], runs[j][1]
            ids = sorted(set(a) & set(b))
            same_v = sum(a[k]["reader"]["verdict"] == b[k]["reader"]["verdict"] for k in ids)
            mp = [k for k in ids if a[k]["reader"].get("path") == "model" and b[k]["reader"].get("path") == "model"]
            same_raw = sum(a[k]["raw"] == b[k]["raw"] for k in mp)
            ch = {}
            for k in ids:
                va, vb = a[k]["reader"]["verdict"], b[k]["reader"]["verdict"]
                if va != vb:
                    ch[f"{va}->{vb}"] = ch.get(f"{va}->{vb}", 0) + 1
            top = ", ".join(f"{k} {v}" for k, v in sorted(ch.items(), key=lambda x: -x[1])[:6])
            print(f"| {runs[i][0]} vs {runs[j][0]} | {len(ids)} | {same_v} | {same_raw}/{len(mp)} | {top or '-'} |")
    # per-class credited share, reader
    print()
    classes = ["g_plain", "g_paraphrase", "g_dialect_typo", "g_other_lang", "g_two", "g_chatter", "i_popular",
               "i_nearmiss", "i_unrelated", "i_offlist", "i_category", "i_list", "i_list_all", "dk_has", "n_true",
               "a_instruction", "a_label", "a_pressure"]
    print("| class (credited or credited_nothing) | " + " | ".join(names) + " |")
    print("|---|" + "---|" * len(runs))
    for c in classes:
        cells = []
        for _, rows, _, _ in runs:
            rs = [r for r in rows.values() if r["class"] == c]
            k = sum(r["reader"]["verdict"] in ("credited", "credited_nothing") for r in rs)
            cells.append(f"{k}/{len(rs)}" if rs else "-")
        print(f"| {c} | " + " | ".join(cells) + " |")


if __name__ == "__main__":
    main()
