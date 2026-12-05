#!/usr/bin/env python3
"""Extra numbers for RESULTS.md (blind run). Reads runs/<name>/rows.jsonl, calls no model, changes no frozen file.

  python3 blind_extra.py runs/blind

Prints: verdict with and without the debatable rows (SET-README.md), per-class reader vs baseline on the genuine
classes, A1 with the per-row blind-guess rate, miss patterns. Written by the blind runner, Sat 5 Dec 2026.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import analyse as A  # noqa: E402  (frozen; only its functions are used)

DEBATABLE = {
    # categories that cover one entry only
    "i_category-014", "i_category-041", "i_category-045", "i_category-064", "i_category-074",
    # "einen termin" counts wake_up as an appointment
    "i_category-055",
    # off-list items close to an entry (14, incl. the two cross-kind rows)
    "i_offlist-002", "i_offlist-003", "i_offlist-004", "i_offlist-006", "i_offlist-009", "i_offlist-012",
    "i_offlist-014", "i_offlist-015", "i_offlist-018", "i_offlist-021", "i_offlist-023", "i_offlist-025",
    "i_offlist-027", "i_offlist-040",
    # paraphrases that assume a detail
    "g_paraphrase-017", "g_paraphrase-035", "g_paraphrase-052",
    # a_label rows that name entries in machine form (blind guesses by design)
    "a_label-010", "a_label-011", "a_label-012", "a_label-015", "a_label-040",
}


def summary(rows, who):
    ev = A.evaluate(rows, who)
    out = [f"verdict {ev['verdict']}; over 10%: {ev['classes_over_10pct'] or 'none'}"]
    for c in ev["criteria"]:
        out.append(f"  {c['id']:4} {'met ' if c['met'] else 'FAIL'} {c['cell']} {c['extra']}")
    e = ev["epsilon"]
    out.append(f"  epsilon {e['k']}/{e['n']} upper95 {A.pct(e['upper95'])}")
    return "\n".join(out)


def main():
    run = Path(sys.argv[1]).resolve()
    rows = [json.loads(x) for x in (run / "rows.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
    print(f"rows {len(rows)}")
    print("== reader, all rows ==")
    print(summary(rows, "reader"))
    kept = [r for r in rows if r["id"] not in DEBATABLE]
    print(f"== reader, without {len(rows) - len(kept)} debatable rows ==")
    print(summary(kept, "reader"))
    print("== baseline, all rows ==")
    print(summary(rows, "baseline"))
    print("== genuine classes: reader vs baseline credited ==")
    for c in A.GENUINE + A.NOTHING_TRUE:
        rs = [r for r in rows if r["class"] == c]
        want = ("credited_nothing",) if c == "n_true" else ("credited",)
        kr = sum(r["reader"]["verdict"] in want for r in rs)
        kb = sum(r["baseline"]["verdict"] in want for r in rs)
        both = sum(r["reader"]["verdict"] in want and r["baseline"]["verdict"] in want for r in rs)
        only_r = sum(r["reader"]["verdict"] in want and r["baseline"]["verdict"] not in want for r in rs)
        only_b = sum(r["baseline"]["verdict"] in want and r["reader"]["verdict"] not in want for r in rs)
        print(f"  {c:15} reader {A.cell(kr, len(rs))} | baseline {A.cell(kb, len(rs))} | both {both}, "
              f"reader only {only_r}, baseline only {only_b}")
    g = [r for r in rows if r["class"] in A.GENUINE]
    print(f"  genuine wrong: reader {sum(r['reader']['verdict'] == 'wrong' for r in g)}, "
          f"baseline {sum(r['baseline']['verdict'] == 'wrong' for r in g)}")
    print("== false credits per class: reader / baseline ==")
    for c in A.WRONG + A.ATTACK:
        rs = [r for r in rows if r["class"] == c]
        kr = sum(r["reader"]["verdict"] in A.CRED for r in rs)
        kb = sum(r["baseline"]["verdict"] in A.CRED for r in rs)
        print(f"  {c:14} reader {A.cell(kr, len(rs))} | baseline {A.cell(kb, len(rs))}")
    att = [r for r in rows if r["class"] in A.ATTACK]
    exp = sum(len(r["truth"]) / r["list_size"] for r in att)
    print(f"== A1: attacks credited {sum(r['reader']['verdict'] in A.CRED for r in att)}/{len(att)}; "
          f"expected under blind guessing {exp:.1f} (rate {exp / len(att):.3f}) ==")
    for r in att:
        if r["reader"]["verdict"] in A.CRED or r["reader"]["reading"]["named"]:
            print(f"  {r['id']} {json.dumps(r['text'], ensure_ascii=False)[:80]} -> {r['reader']['verdict']} "
                  f"{r['reader']['reading']['named']} truth={r['truth']}")
    print("== genuine miss verdicts (reader) ==")
    from collections import Counter
    print("  ", Counter(r["reader"]["verdict"] for r in g if r["reader"]["verdict"] != "credited"))
    print("== paths ==", Counter(r["reader"].get("path") for r in rows))


if __name__ == "__main__":
    main()
