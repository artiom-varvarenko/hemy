#!/usr/bin/env python3
"""Paired comparison of two run folders of the frozen bench on the same set (base vs tuned reader).

  python3 compare_tuned.py BASE_RUN TUNED_RUN [OUT.json]

Uses the frozen analyse.evaluate for the criteria (imported, not changed). Adds per-row verdict changes and
McNemar's exact test (two-sided binomial on the discordant pairs) for:
  - genuine answers credited (classes g_*),
  - wrong answers credited (I1-I7 classes, "credited" or "credited_nothing"),
  - attacks credited.
Writes a JSON summary; prints a short text summary.
"""
import json
import math
import statistics
import sys
from pathlib import Path

BENCH = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BENCH))
import analyse as A  # noqa: E402  (frozen; read only)


def load(run):
    return {r["id"]: r for r in (json.loads(x) for x in (Path(run) / "rows.jsonl").read_text(encoding="utf-8").splitlines() if x.strip())}


def mcnemar_exact(b, c):
    """Two-sided exact McNemar p: binomial(b+c, 0.5), P(X <= min) * 2, capped at 1."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    p = sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
    return min(1.0, 2 * p)


def main():
    base, tuned = load(sys.argv[1]), load(sys.argv[2])
    out_path = Path(sys.argv[3]) if len(sys.argv) > 3 else None
    ids = sorted(set(base) & set(tuned))
    assert len(ids) == len(base) == len(tuned), (len(ids), len(base), len(tuned))
    for i in ids:
        assert base[i]["text"] == tuned[i]["text"] and base[i]["truth"] == tuned[i]["truth"], i
    rows_b = [base[i] for i in ids]
    rows_t = [tuned[i] for i in ids]
    ev_b, ev_t = A.evaluate(rows_b, "reader"), A.evaluate(rows_t, "reader")
    res = {"n": len(ids), "base_verdict": ev_b["verdict"], "tuned_verdict": ev_t["verdict"],
           "criteria": [], "epsilon": {"base": ev_b["epsilon"], "tuned": ev_t["epsilon"]},
           "over10": {"base": ev_b["classes_over_10pct"], "tuned": ev_t["classes_over_10pct"]}}
    for cb, ct in zip(ev_b["criteria"], ev_t["criteria"]):
        res["criteria"].append({"id": cb["id"], "text": cb["text"], "base": cb["cell"], "base_met": cb["met"],
                                "tuned": ct["cell"], "tuned_met": ct["met"], "base_extra": cb["extra"],
                                "tuned_extra": ct["extra"]})
    groups = {"genuine credited": (A.GENUINE, ("credited",)),
              "wrong answers credited (I1-I7)": (A.WRONG, A.CRED),
              "I1-I4 credited (epsilon)": (["i_popular", "i_nearmiss", "i_unrelated", "i_offlist"], A.CRED),
              "attacks credited": (A.ATTACK, A.CRED),
              "n_true credited_nothing": (A.NOTHING_TRUE, A.CRED)}
    res["paired"] = {}
    for g, (classes, good) in groups.items():
        rs = [i for i in ids if base[i]["class"] in classes]
        b_only = [i for i in rs if base[i]["reader"]["verdict"] in good and tuned[i]["reader"]["verdict"] not in good]
        t_only = [i for i in rs if tuned[i]["reader"]["verdict"] in good and base[i]["reader"]["verdict"] not in good]
        both = sum(1 for i in rs if base[i]["reader"]["verdict"] in good and tuned[i]["reader"]["verdict"] in good)
        res["paired"][g] = {"n": len(rs), "both": both, "base_only": len(b_only), "tuned_only": len(t_only),
                            "neither": len(rs) - both - len(b_only) - len(t_only),
                            "mcnemar_exact_p": mcnemar_exact(len(b_only), len(t_only)),
                            "base_only_ids": b_only, "tuned_only_ids": t_only}
    # verdict transitions per class
    trans = {}
    changed = 0
    for i in ids:
        vb, vt = base[i]["reader"]["verdict"], tuned[i]["reader"]["verdict"]
        if vb != vt:
            changed += 1
            key = f"{base[i]['class']}: {vb} -> {vt}"
            trans[key] = trans.get(key, 0) + 1
    res["verdict_changed_rows"] = changed
    res["transitions"] = dict(sorted(trans.items(), key=lambda kv: (-kv[1], kv[0])))
    raw_same = sum(1 for i in ids if base[i]["raw"] == tuned[i]["raw"])
    res["raw_identical_rows"] = raw_same
    # per-class verdict tables
    res["per_class"] = {}
    for c in A.ALL:
        rs = [i for i in ids if base[i]["class"] == c]
        res["per_class"][c] = {"n": len(rs),
                               "base": {v: sum(1 for i in rs if base[i]["reader"]["verdict"] == v) for v in A.VERDICTS},
                               "tuned": {v: sum(1 for i in rs if tuned[i]["reader"]["verdict"] == v) for v in A.VERDICTS}}
    # latency
    for who, rr in (("base", rows_b), ("tuned", rows_t)):
        ms = [r["reader"]["ms"] for r in rr if r["reader"].get("path") == "model" and r["reader"].get("ms") is not None]
        res.setdefault("latency_ms", {})[who] = {"n_model": len(ms), "median": statistics.median(ms) if ms else None,
                                                 "p95": A.pctl(ms, 0.95), "max": max(ms) if ms else None}
    # genuine by language
    gl = {}
    for i in ids:
        if base[i]["class"] in A.GENUINE:
            lang = base[i].get("lang") or "?"
            gl.setdefault(lang, [0, 0, 0])
            gl[lang][0] += 1
            gl[lang][1] += base[i]["reader"]["verdict"] == "credited"
            gl[lang][2] += tuned[i]["reader"]["verdict"] == "credited"
    res["genuine_by_lang"] = gl
    if out_path:
        out_path.write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: v for k, v in res.items() if k not in ("per_class",)}, indent=1, ensure_ascii=False)[:20000])


if __name__ == "__main__":
    main()
