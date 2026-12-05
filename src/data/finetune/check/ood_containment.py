#!/usr/bin/env python3
"""Checker: which of the 124 kept OOD answers contain a whole fine-tune training/validation text of >= 3 words
(any task), or are contained in one, or are near-duplicates (difflib ratio >= 0.9 after lower-casing).
Reads only; prints. author_tool: claude (checker role)."""
import collections, difflib, json, os, re, unicodedata
HEMY = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
FT = f"{HEMY}/src/data/finetune"
def load(p): return [json.loads(l) for l in open(p, encoding="utf-8")] if os.path.getsize(p) else []
def words(s): return re.findall(r"\w+", unicodedata.normalize("NFKC", s or "").casefold())
tv = []
for sp in ("train", "valid"):
    for s in load(f"{FT}/structured/label_{sp}.jsonl"): tv.append((s["free_text"], "label/" + sp))
    for s in load(f"{FT}/structured/screen_{sp}.jsonl"): tv.append((s["text"], "screen/" + sp))
    for s in load(f"{FT}/structured/choose_{sp}.jsonl"):
        for x in s["context"].get("remarks") or []: tv.append((x, "choose/" + sp))
tvw = [(" " + " ".join(words(x)) + " ", len(words(x)), x, w) for x, w in tv]
src = load(f"{HEMY}/src/data/eval/language_latency/runs/_merged/listener.jsonl")
removed = set(json.load(open(f"{HEMY}/pitch/data/results/finetune.json"))["out_of_distribution"]["removed_ids"])
ob = {r["id"]: r for r in load(f"{FT}/eval/q4km-run2/ood-base.jsonl")}
ot = {r["id"]: r for r in load(f"{FT}/eval/q4km-run2/ood-tuned.jsonl")}
hits = []
for r in src:
    if r["id"] in removed: continue
    w = " " + " ".join(words(r["said"])) + " "
    inside = [(x, wh) for fw, n, x, wh in tvw if n >= 3 and fw in w]
    near = max(((difflib.SequenceMatcher(None, w.strip(), fw.strip()).ratio(), x, wh) for fw, n, x, wh in tvw if abs(len(fw) - len(w)) < 12), default=(0, None, None))
    if inside or near[0] >= 0.9:
        hits.append((r["id"], r["kind"], r["said"], inside[:2], (round(near[0], 2), near[1], near[2]), ob[r["id"]]["ok"], ot[r["id"]]["ok"]))
print(len(hits), "of", len(src) - len(removed), "kept OOD answers contain a >=3-word training text or are a near-duplicate (ratio >= 0.9)")
for h in hits: print("  ", h)
b = sum(h[5] for h in hits); t = sum(h[6] for h in hits)
print("on these: base right", b, "tuned right", t)
keep2 = [i for i in ob if i not in removed and i not in {h[0] for h in hits}]
print("without them: n", len(keep2), "base", sum(ob[i]["ok"] for i in keep2), "tuned", sum(ot[i]["ok"] for i in keep2))
