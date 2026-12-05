#!/usr/bin/env python3
"""Build the Hemy fine-tune dataset: generators -> hemy.prompts messages + targets -> rendered prompts.

1. runs the seeded generators (gen_label, gen_screen, gen_choose, gen_phrase) -> data/finetune/structured/*.jsonl
2. builds chat messages and the target with exactly the builders the porter uses at inference
   (hemy.prompts.label_messages/label_target, screen_messages/screen_target, phrase_messages, choose_messages/choose_target)
   -> data/finetune/{train,valid,test}.jsonl  ({"id","task","kind","lang","messages","target",...})
3. renders every prompt with the chat template the app uses, thinking off, through the laptop llama-server
   (POST /apply-template, chat_template_kwargs.enable_thinking=false: byte-identical to what inference sends)
   -> data/finetune/mlx/{train,valid,test}.jsonl ({"prompt": rendered text, "completion": target, ...})
   The training script appends <|assistant_end|> to the completion and masks the prompt.

Usage (from src/): ../.venv/bin/python tools/finetune/build_dataset.py [--server http://127.0.0.1:18080] [--no-render]
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, SRC)

from hemy import prompts as P  # noqa: E402

import gen_choose  # noqa: E402
import gen_label  # noqa: E402
import gen_phrase  # noqa: E402
import gen_screen  # noqa: E402

OUT = os.path.join(SRC, "data", "finetune")

COUNTS = {  # train, valid, test
    "label": (3000, 200, 420),
    "screen": (1300, 100, 240),
    "choose": (700, 60, 150),
}
PHRASE_OVERSAMPLE = 2


def to_chat(ex: dict) -> dict:
    task = ex["task"]
    if task == "label":
        msgs = P.label_messages(ex["question"], ex["options"], ex["free_text"], ex["lang"])
        oid = None if ex["target"] == "NONE" else ex["target"]
        target = P.label_target(ex["options"], oid)
        meta = {"n_options": len(ex["options"]), "dk_shown": any(o["id"] == "dk" for o in ex["options"]),
                "template": ex["template"], "speech_lang": ex["speech_lang"], "target_option": ex["target"]}
    elif task == "screen":
        lab = ex["target"].split()
        target = P.screen_target(lab[0], lab[1] if len(lab) > 1 else None)
        msgs = P.screen_messages(ex["text"], ex["lang"])
        meta = {"speech_lang": ex["speech_lang"], "seed": ex["seed"]}
    elif task == "choose":
        msgs = P.choose_messages(ex["context"], ex["eligible"])
        target = P.choose_target(ex["target_id"], ex["why"])
        meta = {"eligible_ids": [e["id"] for e in ex["eligible"]], "banned_ids": ex["banned_ids"], "target_id": ex["target_id"]}
    elif task == "phrase":
        msgs = P.phrase_messages(ex["template"], ex["lang"], ex["slots"])
        target = ex["target"] or ""
        meta = {"template": ex["template"]["id"], "references": ex.get("references", [])}
    else:
        raise ValueError(task)
    rid = hashlib.sha1(json.dumps([msgs, target], ensure_ascii=False).encode()).hexdigest()[:12]
    return {"id": f"{task}-{rid}", "task": task, "kind": ex.get("kind"), "lang": ex.get("lang", ex.get("context", {}).get("lang")),
            "messages": msgs, "target": target, "meta": meta}


def generate_all(seed: int) -> dict:
    sets = {"train": [], "valid": [], "test": []}
    structured = os.path.join(OUT, "structured")
    os.makedirs(structured, exist_ok=True)
    for split, idx in (("train", 0), ("valid", 1), ("test", 2)):
        parts = {
            "label": gen_label.generate(seed, COUNTS["label"][idx], split),
            "screen": gen_screen.generate(seed, COUNTS["screen"][idx], split),
            "choose": gen_choose.generate(seed, COUNTS["choose"][idx], split),
            "phrase": gen_phrase.examples(split),
        }
        for name, rows in parts.items():
            with open(os.path.join(structured, f"{name}_{split}.jsonl"), "w") as f:
                for r in rows:
                    f.write(json.dumps(r, ensure_ascii=False) + "\n")
            chat = [to_chat(r) for r in rows]
            if name == "phrase" and split == "train":
                chat = chat * PHRASE_OVERSAMPLE
            sets[split] += chat
    return sets


class Renderer:
    def __init__(self, server: str, cache_path: str):
        import httpx
        self.c = httpx.Client(timeout=30)
        self.server = server.rstrip("/")
        self.cache_path = cache_path
        self.cache = {}
        if os.path.exists(cache_path):
            for line in open(cache_path):
                d = json.loads(line)
                self.cache[d["k"]] = d["prompt"]
        self.f = open(cache_path, "a")
        self.calls = 0

    def render(self, messages: list[dict]) -> str:
        k = hashlib.sha1(json.dumps(messages, ensure_ascii=False, sort_keys=True).encode()).hexdigest()
        if k in self.cache:
            return self.cache[k]
        r = self.c.post(self.server + "/apply-template", json={"messages": messages, "chat_template_kwargs": {"enable_thinking": False}})
        r.raise_for_status()
        p = r.json()["prompt"]
        self.cache[k] = p
        self.f.write(json.dumps({"k": k, "prompt": p}, ensure_ascii=False) + "\n")
        self.calls += 1
        return p


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--server", default="http://127.0.0.1:18080")
    ap.add_argument("--no-render", action="store_true")
    a = ap.parse_args()
    t0 = time.time()
    sets = generate_all(a.seed)
    # leakage guard: no identical prompt in train and test
    train_keys = {json.dumps(r["messages"], ensure_ascii=False) for r in sets["train"]}
    before = len(sets["test"])
    sets["test"] = [r for r in sets["test"] if json.dumps(r["messages"], ensure_ascii=False) not in train_keys]
    sets["valid"] = [r for r in sets["valid"] if json.dumps(r["messages"], ensure_ascii=False) not in train_keys]
    print(f"test rows dropped for exact overlap with train: {before - len(sets['test'])}")
    for split, rows in sets.items():
        with open(os.path.join(OUT, f"{split}.jsonl"), "w") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        print(split, len(rows), dict(collections.Counter(r["task"] for r in rows)))
    if a.no_render:
        return
    os.makedirs(os.path.join(OUT, "mlx"), exist_ok=True)
    cache_dir = os.path.expanduser("~/.cache/hemy-finetune")  # speed-up only, kept out of the repo
    os.makedirs(cache_dir, exist_ok=True)
    rnd = Renderer(a.server, os.path.join(cache_dir, "render_cache.jsonl"))
    for split, rows in sets.items():
        with open(os.path.join(OUT, "mlx", f"{split}.jsonl"), "w") as f:
            for r in rows:
                prompt = rnd.render(r["messages"])
                f.write(json.dumps({"id": r["id"], "task": r["task"], "kind": r["kind"], "lang": r["lang"],
                                    "prompt": prompt, "completion": r["target"]}, ensure_ascii=False) + "\n")
    print(f"rendered via {a.server}/apply-template: {rnd.calls} new calls, {time.time() - t0:.1f}s total")


if __name__ == "__main__":
    main()
