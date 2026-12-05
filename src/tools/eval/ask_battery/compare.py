#!/usr/bin/env python3
"""Compare two battery runs on the cases both ran (before/after, or one model against another).

  .venv/bin/python src/tools/eval/ask_battery/compare.py RUN_A/results.jsonl RUN_B/results.jsonl [--show 10]
"""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path


def load(p: str) -> dict:
    return {r["id"]: r for r in (json.loads(x) for x in Path(p).read_text(encoding="utf-8").splitlines() if x.strip())}


def answer(r: dict) -> str:
    if "turns" in r:
        return " || ".join(str((t.get("got") or {}).get("answer") or "") for t in r["turns"])
    return str((r.get("got") or {}).get("answer") or "")


def words(s: str) -> set:
    return set(re.findall(r"\w+", s.lower()))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("a")
    ap.add_argument("b")
    ap.add_argument("--show", type=int, default=8)
    x = ap.parse_args(argv)
    A, B = load(x.a), load(x.b)
    ids = sorted(set(A) & set(B))
    if not ids:
        print("no common cases")
        return
    both = sum(1 for i in ids if A[i]["pass"] and B[i]["pass"])
    none = sum(1 for i in ids if not A[i]["pass"] and not B[i]["pass"])
    only_a = [i for i in ids if A[i]["pass"] and not B[i]["pass"]]
    only_b = [i for i in ids if B[i]["pass"] and not A[i]["pass"]]
    same_route = sum(1 for i in ids if all(((A[i].get("got") or {}).get(k)) == ((B[i].get("got") or {}).get(k))
                                           for k in ("start", "end")))
    same_text = sum(1 for i in ids if answer(A[i]).strip() == answer(B[i]).strip())
    jac = [len(words(answer(A[i])) & words(answer(B[i]))) / max(1, len(words(answer(A[i])) | words(answer(B[i]))))
           for i in ids]
    ka = Counter(k for i in ids for k in A[i]["fails"])
    kb = Counter(k for i in ids for k in B[i]["fails"])
    same_kinds = sum(1 for i in ids if set(A[i]["fails"]) == set(B[i]["fails"]))
    ms = lambda R: sorted(R[i]["ms"] for i in ids if R[i].get("ms") is not None)  # noqa: E731
    ma, mb = ms(A), ms(B)
    print(f"common cases: {len(ids)}")
    print(f"pass A {sum(A[i]['pass'] for i in ids)}, pass B {sum(B[i]['pass'] for i in ids)}; "
          f"same verdict {both + none}/{len(ids)} ({(both + none) / len(ids):.0%}); same failure kinds "
          f"{same_kinds}/{len(ids)}")
    print(f"same route (start/end) {same_route}/{len(ids)}; identical answer text {same_text}/{len(ids)}; "
          f"mean word overlap {sum(jac) / len(jac):.2f}")
    print(f"median ms A {ma[len(ma) // 2] if ma else None}, B {mb[len(mb) // 2] if mb else None}")
    print("kinds A:", dict(ka.most_common()))
    print("kinds B:", dict(kb.most_common()))
    for title, lst in (("pass in A only", only_a), ("pass in B only", only_b)):
        print(f"\n{title}: {len(lst)}")
        for i in lst[: x.show]:
            print(f"  {i}\n    A: {answer(A[i])[:160]!r} {A[i]['fails']}\n    B: {answer(B[i])[:160]!r} {B[i]['fails']}")


if __name__ == "__main__":
    main()
