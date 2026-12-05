#!/usr/bin/env python3
"""Baseline: evaluate the model currently served by llama.cpp (laptop, http://127.0.0.1:18080) on the held-out
test set, with exactly the requests hemy/llm.py sends:
  label / screen / phrase: POST /v1/chat/completions, temperature 0, seed 7, chat_template_kwargs.enable_thinking=false
                           (label: max_tokens 4, logprobs, top_logprobs 8; screen: max_tokens 8; phrase: max_tokens 80)
  choose:                  POST /apply-template + POST /completion with json_schema = prompts.choose_schema(eligible)
The server has one slot shared with the app: keep --max-per-task small (default 120 label, 80 screen, 50 choose, 20 phrase).

Usage (from src/): ../.venv/bin/python tools/finetune/eval_base.py --tag laptop-q4km [--server URL] [--lora-id 0 --lora-scale 1]
Writes data/finetune/eval/<tag>.jsonl and <tag>.summary.json.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import time

import httpx

from metrics import SCORERS, SRC, P, human_prob, label_probs, summarize

LIMITS = {"label": 120, "screen": 80, "choose": 50, "phrase": 20}


def pick_rows(rows, limits, seed=11):
    rng = random.Random(seed)
    out = []
    for task, n in limits.items():
        t = [r for r in rows if r["task"] == task]
        rng.shuffle(t)
        out += t[:n]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--server", default="http://127.0.0.1:18080")
    ap.add_argument("--model", default="apertus")
    ap.add_argument("--tag", default="laptop-base")
    ap.add_argument("--test", default=os.path.join(SRC, "data", "finetune", "test.jsonl"))
    ap.add_argument("--limits", default=json.dumps(LIMITS))
    ap.add_argument("--lora", default="", help='optional llama.cpp per-request LoRA list, e.g. [{"id":0,"scale":1.0}]')
    a = ap.parse_args()
    rows = [json.loads(l) for l in open(a.test)]
    rows = pick_rows(rows, json.loads(a.limits))
    c = httpx.Client(timeout=60)
    base = a.server.rstrip("/")
    lora = json.loads(a.lora) if a.lora else None
    os.makedirs(os.path.join(SRC, "data", "finetune", "eval"), exist_ok=True)
    out_path = os.path.join(SRC, "data", "finetune", "eval", f"{a.tag}.jsonl")
    results = []
    with open(out_path, "w") as f:
        for i, r in enumerate(rows):
            t0 = time.perf_counter()
            top_raw = []
            if r["task"] == "choose":
                tpl = c.post(base + "/apply-template", json={"messages": r["messages"], "chat_template_kwargs": {"enable_thinking": False}}).json()["prompt"]
                eligible = [{"id": x} for x in r["meta"]["eligible_ids"]]
                body = {"prompt": tpl, "n_predict": 120, "temperature": 0.0, "seed": 7, "json_schema": P.choose_schema(eligible)}
                if lora is not None:
                    body["lora"] = lora
                d = c.post(base + "/completion", json=body).json()
                reply = d.get("content", "")
            else:
                mt = {"label": 4, "screen": 8, "phrase": 80}[r["task"]]
                body = {"model": a.model, "messages": r["messages"], "max_tokens": mt, "temperature": 0.0, "seed": 7, "stream": False,
                        "chat_template_kwargs": {"enable_thinking": False}}
                if r["task"] in ("label", "screen"):  # porter.py calls both through llm.label (logprobs, top 8)
                    body.update({"logprobs": True, "top_logprobs": 8})
                if lora is not None:
                    body["lora"] = lora
                d = c.post(base + "/v1/chat/completions", json=body).json()
                ch = (d.get("choices") or [{}])[0]
                reply = (ch.get("message") or {}).get("content") or ""
                top_raw = (((ch.get("logprobs") or {}).get("content")) or [{}])[0].get("top_logprobs") or []
            ms = int((time.perf_counter() - t0) * 1000)
            top = []
            if r["task"] in ("label", "screen"):  # as hemy/llm.py: [{"token", "p": exp(logprob)}] of the first token
                top = [{"token": x.get("token", ""), "p": math.exp(float(x.get("logprob", -99)))} for x in top_raw]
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
                print(f"{i + 1}/{len(rows)}", flush=True)
    summ = summarize(results)
    summ["_meta"] = {"server": a.server, "tag": a.tag, "n": len(results), "time": time.strftime("%F %T"), "limits": json.loads(a.limits), "lora": lora}
    with open(os.path.join(SRC, "data", "finetune", "eval", f"{a.tag}.summary.json"), "w") as f:
        json.dump(summ, f, indent=1, ensure_ascii=False)
    for task, s in summ.items():
        if task.startswith("_"):
            continue
        print(task, json.dumps({k: v for k, v in s.items() if k not in ("by_kind", "by_lang")}))
        print("   by kind:", json.dumps(s["by_kind"]))


if __name__ == "__main__":
    main()
