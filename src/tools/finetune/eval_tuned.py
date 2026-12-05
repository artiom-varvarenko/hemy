#!/usr/bin/env python3
"""Base vs tuned on the Mac Studio with mlx-lm: same 4-bit model, same rendered prompts, same scorers.

Runs the held-out test set (data/finetune/test.jsonl for the scoring fields, mlx/test.jsonl for the rendered
prompts) through the MLX base model, then loads the LoRA adapter into the same model and runs it again.
Greedy decoding; the token sequence is [BOS] + tokens(prompt), exactly as in training and in llama.cpp.
Choose replies are parsed as JSON without a grammar (on llama.cpp the app constrains them with json_schema).

Usage (on the Mac Studio, in ~/hemy-finetune):
  .venv/bin/python eval_tuned.py --model models/apertus-v1.5-8b-mlx-4bit-dwq --adapter adapters/run2 \
      --test data/test_full.jsonl --rendered data/test.jsonl --out eval/run2 [--limit-per-task 200] [--only base|tuned]
Needs metrics.py, gen_phrase.py, common.py and hemy/prompts.py next to it (sync_to_studio.sh copies them).
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import mlx.core as mx  # noqa: E402
from mlx_lm import load  # noqa: E402
from mlx_lm.generate import stream_generate  # noqa: E402
from mlx_lm.sample_utils import make_sampler  # noqa: E402
from mlx_lm.tuner.utils import load_adapters  # noqa: E402

from metrics import SCORERS, human_prob, label_probs, summarize  # noqa: E402

MAX_TOKENS = {"label": 4, "screen": 8, "phrase": 80, "choose": 120}


def first_top(first, inner, k: int = 8) -> list[dict]:
    """Top-k alternatives of the first generated token as [{"token", "p"}], the shape hemy/llm.py builds from
    llama.cpp's top_logprobs, so the porter's probability gates can be applied the same way."""
    order = mx.argsort(-first)[:k]
    lps = first[order].tolist()
    return [{"token": inner.decode([int(t)]), "p": math.exp(lp)} for t, lp in zip(order.tolist(), lps)]


def run(model, tok, rows, rendered, label: str, out_dir: str):
    sampler = make_sampler(temp=0.0)
    inner = tok._tokenizer if hasattr(tok, "_tokenizer") else tok
    results = []
    path = os.path.join(out_dir, f"{label}.jsonl")
    with open(path, "w") as f:
        for i, r in enumerate(rows):
            prompt = rendered[r["id"]]
            ids = [inner.bos_token_id] + inner.encode(prompt, add_special_tokens=False)
            t0 = time.perf_counter()
            reply, first = "", None
            for resp in stream_generate(model, tok, prompt=ids, max_tokens=MAX_TOKENS[r["task"]], sampler=sampler):
                if first is None:
                    first = resp.logprobs  # log-probabilities of the first generated token (whole vocabulary)
                reply += resp.text
            ms = int((time.perf_counter() - t0) * 1000)
            reply = reply.replace("<|assistant_end|>", "").strip()
            top = first_top(first, inner) if (first is not None and r["task"] in ("label", "screen")) else []
            if r["task"] == "label":
                sc = SCORERS["label"](r, reply, label_probs(top))
            elif r["task"] == "screen":
                sc = SCORERS["screen"](r, reply, human_prob(top))
            else:
                sc = SCORERS[r["task"]](r, reply)
            res = {"id": r["id"], "task": r["task"], "kind": r["kind"], "lang": r["lang"], "ms": ms, "reply": reply, "score": sc,
                   "has_banned": bool(r["meta"].get("banned_ids")), "top": [[x["token"], round(x["p"], 4)] for x in top[:4]]}
            results.append(res)
            f.write(json.dumps(res, ensure_ascii=False) + "\n")
            if (i + 1) % 50 == 0:
                print(f"[{label}] {i + 1}/{len(rows)}", flush=True)
    s = summarize(results)
    s["_meta"] = {"label": label, "n": len(results), "time": time.strftime("%F %T")}
    with open(os.path.join(out_dir, f"{label}.summary.json"), "w") as f:
        json.dump(s, f, indent=1, ensure_ascii=False)
    return s


def show(name, s):
    print(f"==== {name}")
    for task, v in s.items():
        if task.startswith("_"):
            continue
        print(task, json.dumps({k: x for k, x in v.items() if k not in ("by_kind", "by_lang")}))
        print("   by kind:", json.dumps(v["by_kind"]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--adapter", default="")
    ap.add_argument("--test", required=True, help="test.jsonl with messages/target/meta (from build_dataset.py)")
    ap.add_argument("--rendered", required=True, help="mlx/test.jsonl with the rendered prompts")
    ap.add_argument("--out", required=True)
    ap.add_argument("--limit-per-task", type=int, default=0)
    ap.add_argument("--only", choices=["base", "tuned", ""], default="")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    rows = [json.loads(l) for l in open(a.test)]
    rendered = {}
    for l in open(a.rendered):
        d = json.loads(l)
        rendered[d["id"]] = d["prompt"]
    rows = [r for r in rows if r["id"] in rendered]
    if a.limit_per_task:
        rng = random.Random(11)
        keep = []
        for task in ("label", "screen", "choose", "phrase"):
            t = [r for r in rows if r["task"] == task]
            rng.shuffle(t)
            keep += t[: a.limit_per_task]
        rows = keep
    print(f"{len(rows)} test rows", flush=True)
    model, tok = load(a.model)
    summaries = {}
    if a.only in ("", "base"):
        summaries["base"] = run(model, tok, rows, rendered, "base", a.out)
        show("base (MLX 4-bit, no adapter)", summaries["base"])
    if a.only in ("", "tuned") and a.adapter:
        model = load_adapters(model, a.adapter)
        model.eval()
        summaries["tuned"] = run(model, tok, rows, rendered, "tuned", a.out)
        show(f"tuned ({a.adapter})", summaries["tuned"])
    if len(summaries) == 2:
        comp = {}
        for task in summaries["base"]:
            if task.startswith("_"):
                continue
            b, t = summaries["base"][task], summaries["tuned"].get(task, {})
            comp[task] = {k: {"base": b.get(k), "tuned": t.get(k)} for k in b if k not in ("by_kind", "by_lang", "n")}
            comp[task]["n"] = b["n"]
            comp[task]["by_kind"] = {k: {"base": b["by_kind"][k]["acc"], "tuned": t.get("by_kind", {}).get(k, {}).get("acc"), "n": b["by_kind"][k]["n"]}
                                     for k in b["by_kind"]}
        with open(os.path.join(a.out, "comparison.json"), "w") as f:
            json.dump(comp, f, indent=1, ensure_ascii=False)
        print("==== comparison written to", os.path.join(a.out, "comparison.json"))
        for task, v in comp.items():
            print(task, "accuracy", v["accuracy"], "n", v["n"])


if __name__ == "__main__":
    main()
