#!/usr/bin/env python3
"""Does the current hemy/prompts.py still build the prompts the adapter was trained on?

Rebuilds the first N structured test rows of every task with the current prompts.py and compares the messages
with data/finetune/test.jsonl (built at training time). Prints identical/changed per task and the first changed
system prompt line. Changed tasks need a re-render (build_dataset.py) and, for a real fix, a retrain.

Usage (from src/): ../.venv/bin/python tools/finetune/check_drift.py [--n 40]
"""
import argparse
import difflib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, SRC)

import build_dataset as B  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--n", type=int, default=40)
a = ap.parse_args()
D = os.path.join(SRC, "data", "finetune")
old = {}
for line in open(os.path.join(D, "test.jsonl")):
    r = json.loads(line)
    old.setdefault(r["task"], []).append(r)
status = 0
for task in ("label", "screen", "choose", "phrase"):
    rows = [json.loads(l) for l in open(os.path.join(D, "structured", f"{task}_test.jsonl"))][: a.n]
    same = changed = 0
    first = None
    old_by_target = old.get(task, [])
    for ex in rows:
        new = B.to_chat(ex)
        match = next((o for o in old_by_target if o["id"] == new["id"]), None)
        if match:
            same += 1
        else:
            changed += 1
            if first is None and old_by_target:
                first = (old_by_target[0]["messages"][0]["content"], new["messages"][0]["content"])
    print(f"{task:7s} identical {same:3d}  changed {changed:3d}")
    if changed:
        status = 1
        o, n = first
        diff = [d for d in difflib.unified_diff(o.split(". "), n.split(". "), lineterm="", n=0) if d[:1] in "+-" and d[:3] not in ("+++", "---")]
        print("   system prompt diff (first lines):", *diff[:6], sep="\n   ")
sys.exit(status)
