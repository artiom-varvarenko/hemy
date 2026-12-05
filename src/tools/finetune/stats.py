#!/usr/bin/env python3
"""Print markdown count tables (task x split, kind, language) for data/finetune/README.md."""
import collections
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.abspath(os.path.join(HERE, "..", "..", "data", "finetune"))

rows = {s: [json.loads(l) for l in open(os.path.join(D, f"{s}.jsonl"))] for s in ("train", "valid", "test")}
tasks = ["label", "screen", "choose", "phrase"]
print("| task | train | valid | test |\n|---|---|---|---|")
for t in tasks:
    print(f"| {t} | " + " | ".join(str(sum(1 for r in rows[s] if r["task"] == t)) for s in ("train", "valid", "test")) + " |")
print(f"| all | {len(rows['train'])} | {len(rows['valid'])} | {len(rows['test'])} |\n")
for t in tasks:
    kinds = sorted({r["kind"] for s in rows for r in rows[s] if r["task"] == t})
    print(f"**{t}** by kind (train / valid / test)\n")
    print("| kind | train | valid | test |\n|---|---|---|---|")
    for k in kinds:
        print(f"| {k} | " + " | ".join(str(sum(1 for r in rows[s] if r["task"] == t and r["kind"] == k)) for s in ("train", "valid", "test")) + " |")
    print()
print("**Language of the screen (question, options, guest-language field) by task, train / test**\n")
print("| task | en | de | fr | it |\n|---|---|---|---|---|")
for t in tasks:
    cells = []
    for l in ("en", "de", "fr", "it"):
        cells.append(f"{sum(1 for r in rows['train'] if r['task'] == t and r['lang'] == l)} / {sum(1 for r in rows['test'] if r['task'] == t and r['lang'] == l)}")
    print(f"| {t} | " + " | ".join(cells) + " |")
print()
sl = collections.Counter()
for s in rows:
    for r in rows[s]:
        if r["task"] in ("label", "screen"):
            sl[(r["task"], r["meta"].get("speech_lang"), s)] += 1
print("**Language the guest speaks (label and screen), train / test**\n")
langs = sorted({k[1] for k in sl})
print("| task | " + " | ".join(langs) + " |\n|---|" + "---|" * len(langs))
for t in ("label", "screen"):
    print(f"| {t} | " + " | ".join(f"{sl[(t, l, 'train')]} / {sl[(t, l, 'test')]}" for l in langs) + " |")
print()
tg = collections.Counter(r["target"] if r["target"] in ("NONE",) else "letter" for r in rows["train"] if r["task"] == "label")
print(f"label targets in train: {dict(tg)}; dk option shown in {sum(1 for r in rows['train'] if r['task'] == 'label' and r['meta']['dk_shown'])} of {sum(1 for r in rows['train'] if r['task'] == 'label')}")
sc = collections.Counter(r["target"] for r in rows["train"] if r["task"] == "screen")
print(f"screen targets in train: {dict(sc)}")
