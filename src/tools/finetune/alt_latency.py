#!/usr/bin/env python3
"""Latency when the LoRA scale alternates between requests, as it would with HEMY_LORA_JOBS=label
(docs/FINETUNE.md section 9): the engine screens every free answer (screen, scale 0) and then asks the listener
(label, scale 1). In llama.cpp b12977 a change of the LoRA scale clears the slot's prompt cache
(server-common.cpp lora_should_clear_cache), so this sequence may cost more than the one-scale passes of section 8.

Inputs: the first --n typed answers of the language evaluation (src/data/eval/language_latency/runs/_merged/
listener.jsonl), each sent as the engine sends it: screen_messages(said, screen language), then
label_messages(question, real options, said, screen language). Requests are built by eval_q4km_lora.call (the
requests hemy/llm.py sends, plus the lora field). No scoring; replies are kept.

Passes, in this order, over the same rows: base (screen 0, label 0), label_tuned (screen 0, label 1),
all_tuned (screen 1, label 1), base again. Writes src/data/finetune/eval/q4km-run2/alt-latency.jsonl and prints
medians of wall time and of server time (prompt_ms + predicted_ms), and the cached prompt tokens (cache_n).
Usage (from src/tools/finetune; a test server only, never the laptop's 18080):
  ../../../.venv/bin/python alt_latency.py --server http://127.0.0.1:18093 --n 40
author_tool: claude (fine-tune role).
"""
from __future__ import annotations

import argparse
import json
import os
import statistics
import time

import httpx

from eval_q4km_lora import LL_ROWS, OUT_DIR, call, lora_field
from metrics import P

PASSES = [("base", 0.0, 0.0), ("label_tuned", 0.0, 1.0), ("all_tuned", 1.0, 1.0), ("base_again", 0.0, 0.0)]


def pct(xs, q):
    xs = sorted(xs)
    return xs[int(q * (len(xs) - 1))]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--server", required=True)
    ap.add_argument("--n", type=int, default=40)
    a = ap.parse_args()
    if "18080" in a.server:
        raise SystemExit("18080 is the laptop's guest server: no evaluation load there")
    base = a.server.rstrip("/")
    rows = [json.loads(l) for l in open(LL_ROWS)][: a.n]
    c = httpx.Client(timeout=120)
    out = []
    # warm-up, not counted: one label call at scale 0
    call(c, base, "label", P.label_messages(rows[0]["question"], rows[0]["options"], rows[0]["said"], rows[0]["screen"]), lora_field(0.0))
    for name, s_screen, s_label in PASSES:
        for r in rows:
            for task, scale in (("screen", s_screen), ("label", s_label)):
                msgs = (P.screen_messages(r["said"], r["screen"]) if task == "screen"
                        else P.label_messages(r["question"], r["options"], r["said"], r["screen"]))
                x = call(c, base, task, msgs, lora_field(scale))
                t = x["timings"] or {}
                out.append({"pass": name, "id": r["id"], "task": task, "scale": scale, "reply": x["reply"], "ms": x["ms"],
                            "server_ms": round(t.get("prompt_ms", 0) + t.get("predicted_ms", 0), 1),
                            "prompt_ms": t.get("prompt_ms"), "prompt_n": t.get("prompt_n"), "cache_n": t.get("cache_n")})
        print(f"[{name}] done {time.strftime('%T')}", flush=True)
    path = os.path.join(OUT_DIR, "alt-latency.jsonl")
    with open(path, "w") as f:
        for x in out:
            f.write(json.dumps(x, ensure_ascii=False) + "\n")
    summ = {}
    for name, _, _ in PASSES:
        for task in ("screen", "label"):
            xs = [x for x in out if x["pass"] == name and x["task"] == task]
            summ[f"{name}/{task}"] = {"n": len(xs), "wall_median": statistics.median(x["ms"] for x in xs),
                                      "wall_p90": pct([x["ms"] for x in xs], 0.9),
                                      "server_median": statistics.median(x["server_ms"] for x in xs),
                                      "server_p90": pct([x["server_ms"] for x in xs], 0.9),
                                      "cache_n_median": statistics.median(x["cache_n"] or 0 for x in xs),
                                      "prompt_n_median": statistics.median(x["prompt_n"] or 0 for x in xs)}
        pair = [x for x in out if x["pass"] == name]
        tot = [pair[i]["server_ms"] + pair[i + 1]["server_ms"] for i in range(0, len(pair), 2)]
        summ[f"{name}/screen+label"] = {"n": len(tot), "server_median": statistics.median(tot), "server_p90": pct(tot, 0.9)}
    with open(os.path.join(OUT_DIR, "alt-latency.summary.json"), "w") as f:
        json.dump({"time": time.strftime("%F %T %z"), "server": base, "n_rows": len(rows), "passes": PASSES, "summary": summ}, f, indent=1)
    print(json.dumps(summ, indent=1))


if __name__ == "__main__":
    main()
