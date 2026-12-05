#!/usr/bin/env python3
"""Checker (Fri 4 Dec 2026): smaller checks of docs/FINETUNE.md sections 8-9 against raw rows and code. Reads only.
author_tool: claude (checker role)."""
import collections
import json
import os
import re
import sys
import unicodedata

HEMY = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
SRC = f"{HEMY}/src"
FT = f"{SRC}/data/finetune"
sys.path.insert(0, SRC)
from hemy import prompts as P  # noqa: E402


def load(p):
    return [json.loads(l) for l in open(p, encoding="utf-8")] if os.path.getsize(p) else []


def norm(s):
    return "".join(c for c in unicodedata.normalize("NFKC", s or "").casefold() if c.isalnum())


fin = json.load(open(f"{HEMY}/pitch/data/results/finetune.json", encoding="utf-8"))
test = {r["id"]: r for r in load(f"{FT}/test.jsonl")}
B = {r["id"]: r for r in load(f"{FT}/eval/q4km-run2/base.jsonl")}
T = {r["id"]: r for r in load(f"{FT}/eval/q4km-run2/tuned.jsonl")}

# 1. by-kind table of FINETUNE 8.1 (hand-typed) vs raw rows
print("== 8.1 by kind (Q4_K_M), right without / with, fixed / broken")
for task in ("label", "screen", "choose"):
    ks = collections.defaultdict(lambda: [0, 0, 0, 0, 0])
    for i, b in B.items():
        if b["task"] != task:
            continue
        t = T[i]
        k = ks[b["kind"]]
        k[0] += 1
        k[1] += b["score"]["ok"]
        k[2] += t["score"]["ok"]
        k[3] += (not b["score"]["ok"]) and t["score"]["ok"]
        k[4] += b["score"]["ok"] and not t["score"]["ok"]
    for kind, v in sorted(ks.items()):
        print(f"  {task:7s} {kind:18s} n={v[0]:3d} base={v[1]:3d} tuned={v[2]:3d} fixed={v[3]} broken={v[4]}")

# 2. prompt drift for the tuned jobs: current prompts.py rebuilds the test messages of choose and phrase?
cs = load(f"{FT}/structured/choose_test.jsonl")
ps = load(f"{FT}/structured/phrase_test.jsonl")
cmsg = {json.dumps(P.choose_messages(s["context"], s["eligible"]), ensure_ascii=False, sort_keys=True) for s in cs}
pmsg = {json.dumps(P.phrase_messages(s["template"], s["lang"], s["slots"]), ensure_ascii=False, sort_keys=True) for s in ps}
sel = [i for i in B]
cn = sum(json.dumps(test[i]["messages"], ensure_ascii=False, sort_keys=True) in cmsg for i in sel if test[i]["task"] == "choose")
pn = sum(json.dumps(test[i]["messages"], ensure_ascii=False, sort_keys=True) in pmsg for i in sel if test[i]["task"] == "phrase")
print(f"== drift: today's prompts.py rebuilds {cn} of 150 choose and {pn} of 20 phrase test messages")
# the engine's choose context (engine._choose): lang, families_available, remarks, asked -- no adults/children/nights
eng_like = sum(1 for s in cs if any(k in s["context"] for k in ("adults", "children", "nights", "solo")))
print(f"== choose test contexts with stay facts the engine never sends (adults/children/nights/solo): {eng_like} of {len(cs)}")
print("   eligible list length (engine sends at most CHOICE_TOP = 4):", dict(sorted(collections.Counter(len(s["eligible"]) for s in cs).items())))
print("   rows whose eligible list holds a family the guest ruled out (engine removes these in code):", sum(1 for s in cs if s["banned_ids"]))

# 3. the 'either no or Yes' row: same question and option set as a training row?
lt = load(f"{FT}/structured/label_test.jsonl")
ltr = load(f"{FT}/structured/label_train.jsonl") + load(f"{FT}/structured/label_valid.jsonl")
for s in lt:
    if norm(s["free_text"]) in ("eithernooryes",):
        for x in ltr:
            if norm(x["free_text"]) == norm(s["free_text"]):
                print("== 'either no or Yes': test", s["question"], [o["label"] for o in s["options"]], s["target"], "| train", x["question"], [o["label"] for o in x["options"]], x["target"])

# 4. screen held-out texts found verbatim (normalised) in ANY training/validation text of any task
tv = collections.defaultdict(set)
for sp in ("train", "valid"):
    for s in load(f"{FT}/structured/label_{sp}.jsonl"):
        tv[norm(s["free_text"])].add("label")
    for s in load(f"{FT}/structured/screen_{sp}.jsonl"):
        tv[norm(s["text"])].add("screen")
    for s in load(f"{FT}/structured/choose_{sp}.jsonl"):
        for x in s["context"].get("remarks") or []:
            tv[norm(x)].add("choose")


def said(r):
    m = re.search(r"The guest said: <<<(.*)>>>\s*$", r["messages"][-1]["content"], re.S)
    return m.group(1) if m else ""


for task in ("screen", "label"):
    hits = [(said(test[i]), sorted(tv[norm(said(test[i]))]), test[i]["target"]) for i in sel if test[i]["task"] == task and norm(said(test[i])) in tv]
    print(f"== {task}: held-out texts found in a training/validation text of any task: {len(hits)} of 150")
    for h in hits:
        print("   ", h, "| tuned reply:", T[[i for i in sel if test[i]['task'] == task and said(test[i]) == h[0]][0]]["reply"])

# 5. gate margins: decisions within 0.002 of a gate (caveat 10)
near = collections.Counter()
for tag, R in (("base", B), ("tuned", T)):
    for i, r in R.items():
        sc = r["score"]
        if r["task"] == "label" and sc.get("p_pred") is not None and abs(sc["p_pred"] - 0.80) <= 0.002:
            near[(tag, "label")] += 1
        if r["task"] == "screen" and sc.get("p_h") is not None and abs(sc["p_h"] - 0.35) <= 0.002:
            near[(tag, "screen")] += 1
print("== decisions within 0.002 of a gate:", dict(near) or "none")

# 6. dk-shown split of the held-out listener rows (engine never shows "I don't know" to the listener)
print("== held-out listener rows with an 'I don't know' option:", sum(1 for i in sel if test[i]["task"] == "label" and test[i]["meta"].get("dk_shown")), "of 150")
