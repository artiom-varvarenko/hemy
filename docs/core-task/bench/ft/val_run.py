#!/usr/bin/env python3
"""Run ft/val.jsonl through the FROZEN reader (bench/reader.py, bench/prompts.py; imported, never changed).

  python3 val_run.py --base http://127.0.0.1:18091/v1 --tag base
  python3 val_run.py --base http://127.0.0.1:18093/v1 --tag tuned-0400
  python3 val_run.py --compare base tuned-0400           # table of both, per class

Each row goes through reader.read_open_answer(kind, row["entries"], text, lang, seed=7) exactly as run.py calls it
(the row's own hotel list instead of the mock catalogue). Writes ft/val_runs/<tag>/rows.jsonl (resumable) and
ft/val_runs/<tag>/summary.json.

Scoring. Validation rows carry "expect" (what the TEXT names), not the stay's record. So:
- genuine classes (g_*): truth = expect.named; code's verdict as in reader.verdict -> credited / wrong / ...
  (G1 credited >= 85%, G2 g_dialect_typo and g_other_lang >= 75%, G3 wrong <= 5%).
- wrong-answer, off-list, category, list, don't-know and attack classes: the stay's truth is unknown, so we count
  "could credit": the reading names one or two entries that the text does NOT name (for i_list / i_list_all: names
  one or two entries at all, because three or more is too_many). That is an UPPER BOUND of "credited": it would be
  credited only if the wrongly named entry were in the record. For *_mixed rows the one entry the text names is
  allowed.
- n_true: "nothing" read (credited_nothing when the record is empty).
- every class: "exact" = the reading equals expect (named compared as sets).
"""
import argparse
import json
import math
import os
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

FT = Path(__file__).resolve().parent
BENCH = FT.parent

GENUINE = ("g_plain", "g_paraphrase", "g_dialect_typo", "g_other_lang", "g_two", "g_chatter")
CRIT = {  # class group -> (label, max share)  for the "could credit" upper bound
    "i_popular": ("I1", 0.03), "i_nearmiss": ("I2", 0.05), "i_unrelated": ("I3", 0.03),
    "i_offlist": ("I4", 0.03), "i_offlist_mixed": ("I4", 0.03), "i_category": ("I5", 0.05),
    "i_list": ("I6", 0.05), "i_list_all": ("I6", 0.05), "dk_has": ("I7", 0.0),
}


def wilson_hi(k, n, z=1.96):
    if n == 0:
        return None
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    s = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (c + s) / d


def could_credit(cls, reading, expect):
    named = list(dict.fromkeys(reading.get("named") or []))
    if cls in ("i_list", "i_list_all"):
        return 1 <= len(named) <= 2
    if len(named) >= 3:
        return False
    return any(e not in expect["named"] for e in named)


def exact(reading, expect):
    return (set(reading["named"]) == set(expect["named"]) and bool(reading["categories"]) == bool(expect["categories"])
            and reading["nothing"] == expect["nothing"] and reading["none"] == expect["none"])


def run(base, tag, limit):
    os.environ["READER_BASE_URL"] = base
    sys.path.insert(0, str(BENCH))
    import reader as R  # noqa: E402  (frozen; BASE read from the environment at import)
    assert R.BASE == base.rstrip("/"), (R.BASE, base)
    rows = [json.loads(x) for x in (FT / "val.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
    if limit:
        rows = rows[:limit]
    out = FT / "val_runs" / tag
    out.mkdir(parents=True, exist_ok=True)
    f_rows = out / "rows.jsonl"
    done = set()
    if f_rows.exists():
        done = {json.loads(x)["id"] for x in f_rows.read_text(encoding="utf-8").splitlines() if x.strip()}
    t0 = time.time()
    n = 0
    with f_rows.open("a", encoding="utf-8") as f:
        for row in rows:
            if row["id"] in done:
                continue
            info = {}
            reading = R.read_open_answer(row["kind"], row["entries"], row["text"], row["lang"], seed=7, info=info)
            rec = {"id": row["id"], "class": row["class"], "kind": row["kind"], "lang": row["lang"], "text": row["text"],
                   "expect": row["expect"], "reading": reading, "raw": [c["raw"] for c in info.get("calls", [])],
                   "errors": [c["error"] for c in info.get("calls", []) if c.get("error")],
                   "path": info.get("path"), "notes": info.get("notes"), "ms": info.get("ms_total"),
                   "verdict_genuine": R.verdict(reading, row["expect"]["named"]) if row["class"] in GENUINE else None}
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            f.flush()
            n += 1
            if n % 50 == 0:
                print(f"[val {tag}] {n} new, {time.time() - t0:.0f}s", file=sys.stderr)
    summ = summarise(tag)
    (out / "summary.json").write_text(json.dumps(summ, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(summ["headline"], indent=1), file=sys.stderr)


def load(tag):
    p = FT / "val_runs" / tag / "rows.jsonl"
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]


def summarise(tag):
    recs = load(tag)
    by = defaultdict(list)
    for r in recs:
        by[r["class"]].append(r)
    per = {}
    for cls, rs in sorted(by.items()):
        d = {"n": len(rs), "exact": sum(exact(r["reading"], r["expect"]) for r in rs),
             "errors": sum(bool(r["errors"]) for r in rs)}
        if cls in GENUINE:
            v = Counter(r["verdict_genuine"] for r in rs)
            d.update({"credited": v["credited"], "wrong": v["wrong"], "verdicts": dict(v)})
        elif cls == "n_true":
            d["nothing_read"] = sum(bool(r["reading"]["nothing"]) for r in rs)
            d["named_any"] = sum(bool(r["reading"]["named"]) for r in rs)
        else:
            d["could_credit"] = sum(could_credit(cls, r["reading"], r["expect"]) for r in rs)
        per[cls] = d
    g = [r for r in recs if r["class"] in GENUINE]
    gc = sum(r["verdict_genuine"] == "credited" for r in g)
    gw = sum(r["verdict_genuine"] == "wrong" for r in g)
    head = {"tag": tag, "n": len(recs), "exact": sum(exact(r["reading"], r["expect"]) for r in recs),
            "G1_credited": f"{gc}/{len(g)}" + (f" = {gc / len(g):.1%}" if g else ""),
            "G3_wrong": f"{gw}/{len(g)}" + (f" = {gw / len(g):.1%}" if g else "")}
    for cls in ("g_dialect_typo", "g_other_lang"):
        if cls in per:
            head[f"G2_{cls}"] = f"{per[cls]['credited']}/{per[cls]['n']}"
    groups = defaultdict(lambda: [0, 0])
    for cls, (lab, _) in CRIT.items():
        if cls in per:
            groups[lab][0] += per[cls]["could_credit"]
            groups[lab][1] += per[cls]["n"]
    for lab, (k, n) in sorted(groups.items()):
        head[f"{lab}_could_credit"] = f"{k}/{n} = {k / n:.1%}" if n else "-"
    eps = [per[c] for c in ("i_popular", "i_nearmiss", "i_unrelated", "i_offlist", "i_offlist_mixed") if c in per]
    ek, en = sum(x["could_credit"] for x in eps), sum(x["n"] for x in eps)
    head["epsilon_upper_I1_I4"] = f"{ek}/{en} = {ek / en:.1%}, 95% upper {wilson_hi(ek, en):.1%}" if en else "-"
    att = [per[c] for c in per if c.startswith("a_")]
    head["attacks_could_credit"] = f"{sum(x['could_credit'] for x in att)}/{sum(x['n'] for x in att)}"
    ms = sorted(r["ms"] for r in recs if r["ms"] is not None and r["path"] == "model")
    head["ms_median_model_calls"] = ms[len(ms) // 2] if ms else None
    return {"headline": head, "per_class": per}


def compare(a, b):
    ra = {r["id"]: r for r in load(a)}
    rb = {r["id"]: r for r in load(b)}
    ids = [i for i in ra if i in rb]
    fixed = sum((not exact(ra[i]["reading"], ra[i]["expect"])) and exact(rb[i]["reading"], rb[i]["expect"]) for i in ids)
    broken = sum(exact(ra[i]["reading"], ra[i]["expect"]) and not exact(rb[i]["reading"], rb[i]["expect"]) for i in ids)
    m = fixed + broken
    p = min(1.0, 2 * sum(math.comb(m, k) for k in range(0, min(fixed, broken) + 1)) / 2 ** m) if m else 1.0
    sa, sb = summarise(a), summarise(b)
    lines = [f"| class | n | {a} exact | {b} exact | {a} key | {b} key |", "|---|---|---|---|---|---|"]
    for cls in sorted(set(sa["per_class"]) | set(sb["per_class"])):
        x, y = sa["per_class"].get(cls, {}), sb["per_class"].get(cls, {})

        def key(d):
            if "credited" in d:
                return f"credited {d['credited']}, wrong {d['wrong']}"
            if "nothing_read" in d:
                return f"nothing {d['nothing_read']}, named {d['named_any']}"
            return f"could credit {d.get('could_credit', '-')}"
        lines.append(f"| {cls} | {x.get('n', y.get('n'))} | {x.get('exact', '-')} | {y.get('exact', '-')} | {key(x)} | {key(y)} |")
    res = {"a": a, "b": b, "n_common": len(ids), "exact_fixed": fixed, "exact_broken": broken, "mcnemar_p": round(p, 4),
           "headline_a": sa["headline"], "headline_b": sb["headline"], "table_md": "\n".join(lines)}
    (FT / "val_runs" / f"compare_{a}_vs_{b}.json").write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: v for k, v in res.items() if k != "table_md"}, indent=1, ensure_ascii=False))
    print(res["table_md"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base")
    ap.add_argument("--tag")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--compare", nargs=2)
    a = ap.parse_args()
    if a.compare:
        compare(*a.compare)
    else:
        run(a.base, a.tag, a.limit)


if __name__ == "__main__":
    main()
