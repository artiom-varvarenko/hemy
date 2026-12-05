#!/usr/bin/env python3
"""Re-score saved evaluation replies with the current metrics.py (no model calls).

Reads an eval jsonl written by eval_base.py or eval_tuned.py (rows with id, reply and, for label/screen, the first
token's top alternatives "top": [[token, p], ...]) plus the test set, recomputes every score and writes
<file>.summary.json next to it (or to --out). Old files without "top" get no porter-gate metrics.

Usage (from src/): ../.venv/bin/python tools/finetune/rescore.py data/finetune/eval/laptop-q4km-base-v3.jsonl
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from metrics import SCORERS, SRC, human_prob, label_probs, summarize  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("eval_jsonl")
ap.add_argument("--test", default=os.path.join(SRC, "data", "finetune", "test.jsonl"))
ap.add_argument("--out", default="")
a = ap.parse_args()
test = {}
for line in open(a.test):
    r = json.loads(line)
    test[r["id"]] = r
results, missing = [], 0
for line in open(a.eval_jsonl):
    e = json.loads(line)
    row = test.get(e["id"])
    if row is None:
        missing += 1
        continue
    top = [{"token": t, "p": p} for t, p in e.get("top") or []]
    if row["task"] == "label":
        sc = SCORERS["label"](row, e["reply"], label_probs(top) if "top" in e else None)
    elif row["task"] == "screen":
        sc = SCORERS["screen"](row, e["reply"], human_prob(top) if "top" in e else None)
    else:
        sc = SCORERS[row["task"]](row, e["reply"])
    results.append({**e, "score": sc})
summ = summarize(results)
summ["_meta"] = {"rescored_from": os.path.basename(a.eval_jsonl), "n": len(results), "missing_test_rows": missing}
out = a.out or a.eval_jsonl[: -len(".jsonl")] + ".summary.json"
with open(out, "w") as f:
    json.dump(summ, f, indent=1, ensure_ascii=False)
for task, s in summ.items():
    if not task.startswith("_"):
        print(task, json.dumps({k: v for k, v in s.items() if k not in ("by_kind", "by_lang")}))
print("written", out, "| rows not in the test set:", missing)
