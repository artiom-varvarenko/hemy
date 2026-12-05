#!/usr/bin/env python3
"""QLoRA fine-tune of Apertus v1.5 8B (MLX 4-bit) on the Hemy porter jobs. Runs on Apple silicon (Mac Studio).

Input: data/finetune/mlx/{train,valid}.jsonl with {"prompt": <prompt rendered by the app's chat template,
thinking off>, "completion": <target>}. Every sequence is tokenized as
    [BOS] + tokens(prompt) + tokens(completion) + [<|assistant_end|>]
exactly like llama.cpp sees it at inference (BOS added, special tokens parsed), and the loss covers only the
completion tokens and the end token (prompt masked).

Uses mlx_lm.tuner (linear_to_lora_layers, trainer.train) with its own dataset and loss (the mask ends at the
last real token).

Example:
  .venv/bin/python train_mlx.py --model models/apertus-v1.5-8b-mlx-4bit-dwq --data data \
      --adapter-path adapters/run1 --iters 1200 --batch-size 4 --rank 16 --scale 10 --lr 5e-5 --num-layers 16
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import time
from pathlib import Path

import mlx.core as mx
import mlx.nn as nn
import mlx.optimizers as optim
import numpy as np
from mlx_lm import load
from mlx_lm.tuner.trainer import TrainingArgs, train
from mlx_lm.tuner.utils import build_schedule, linear_to_lora_layers, print_trainable_parameters

END_TOKEN = "<|assistant_end|>"


class PromptCompletionDataset:
    """Pre-tokenized (tokens, offset) pairs; offset = number of prompt tokens (loss starts there)."""

    def __init__(self, rows, tokenizer, max_seq: int, task_weights: dict | None = None, seed: int = 0):
        tok = tokenizer._tokenizer if hasattr(tokenizer, "_tokenizer") else tokenizer
        bos = tok.bos_token_id
        end_id = tok.convert_tokens_to_ids(END_TOKEN)
        assert isinstance(end_id, int) and end_id >= 0, "end token missing"
        self.items = []
        self.skipped = 0
        rng = random.Random(seed)
        expanded = []
        for r in rows:
            w = (task_weights or {}).get(r.get("task"), 1.0)
            n = int(w) + (1 if rng.random() < (w - int(w)) else 0)
            expanded += [r] * n
        for r in expanded:
            p = [bos] + tok.encode(r["prompt"], add_special_tokens=False)
            c = tok.encode(r["completion"], add_special_tokens=False) + [end_id]
            ids = p + c
            if len(ids) > max_seq:
                self.skipped += 1
                continue
            self.items.append((ids, len(p)))

    def __getitem__(self, i):
        return self.items[i]

    def __len__(self):
        return len(self.items)


def masked_loss(model, batch, lengths):
    """Cross-entropy on target positions offset .. length-1 (completion + end token), nothing after."""
    inputs = batch[:, :-1]
    targets = batch[:, 1:]
    logits = model(inputs)
    pos = mx.arange(1, targets.shape[1] + 1)  # position in `batch` of each target token
    mask = mx.logical_and(pos >= lengths[:, 0:1], pos < lengths[:, 1:])
    ce = nn.losses.cross_entropy(logits, targets) * mask
    ntoks = mask.sum()
    return ce.astype(mx.float32).sum() / ntoks, ntoks


def read_jsonl(path):
    with open(path) as f:
        return [json.loads(l) for l in f if l.strip()]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--data", required=True, help="folder with train.jsonl and valid.jsonl (prompt/completion)")
    ap.add_argument("--adapter-path", required=True)
    ap.add_argument("--iters", type=int, default=1000)
    ap.add_argument("--batch-size", type=int, default=4)
    ap.add_argument("--grad-accum", type=int, default=1)
    ap.add_argument("--lr", type=float, default=5e-5)
    ap.add_argument("--warmup", type=int, default=40)
    ap.add_argument("--rank", type=int, default=16)
    ap.add_argument("--scale", type=float, default=10.0)
    ap.add_argument("--dropout", type=float, default=0.05)
    ap.add_argument("--num-layers", type=int, default=16)
    ap.add_argument("--max-seq", type=int, default=1024)
    ap.add_argument("--save-every", type=int, default=100)
    ap.add_argument("--eval-every", type=int, default=200)
    ap.add_argument("--val-batches", type=int, default=25)
    ap.add_argument("--report-every", type=int, default=10)
    ap.add_argument("--grad-checkpoint", action="store_true")
    ap.add_argument("--mem-limit-gb", type=float, default=18.0, help="soft cap for MLX memory (protects other services)")
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--task-weights", default='{"label": 1.0, "screen": 1.0, "choose": 1.0, "phrase": 1.0}')
    a = ap.parse_args()

    mx.random.seed(a.seed)
    np.random.seed(a.seed)
    if a.mem_limit_gb > 0:
        mx.set_memory_limit(int(a.mem_limit_gb * 1024 ** 3))
        mx.set_cache_limit(int(2 * 1024 ** 3))

    t0 = time.time()
    model, tokenizer = load(a.model)
    print(f"loaded {a.model} in {time.time() - t0:.1f}s", flush=True)

    weights = json.loads(a.task_weights)
    train_rows = read_jsonl(os.path.join(a.data, "train.jsonl"))
    valid_rows = read_jsonl(os.path.join(a.data, "valid.jsonl"))
    train_set = PromptCompletionDataset(train_rows, tokenizer, a.max_seq, weights, a.seed)
    valid_set = PromptCompletionDataset(valid_rows, tokenizer, a.max_seq, None, a.seed)
    lens = [len(x[0]) for x in train_set.items]
    tgt = [len(x[0]) - x[1] for x in train_set.items]
    print(f"train {len(train_set)} (skipped {train_set.skipped} > {a.max_seq} tokens), valid {len(valid_set)}; "
          f"tokens per example mean {np.mean(lens):.0f} max {max(lens)}; target tokens mean {np.mean(tgt):.1f}", flush=True)

    model.freeze()
    lora_parameters = {"rank": a.rank, "scale": a.scale, "dropout": a.dropout}
    linear_to_lora_layers(model, a.num_layers, lora_parameters)
    print_trainable_parameters(model)

    out = Path(a.adapter_path)
    out.mkdir(parents=True, exist_ok=True)
    cfg = {"fine_tune_type": "lora", "num_layers": a.num_layers, "lora_parameters": lora_parameters, "model": a.model,
           "iters": a.iters, "batch_size": a.batch_size, "learning_rate": a.lr, "warmup": a.warmup, "max_seq_length": a.max_seq,
           "grad_accumulation_steps": a.grad_accum, "seed": a.seed, "task_weights": weights, "data": a.data,
           "loss": "completion + <|assistant_end|> only; prompt masked", "created": time.strftime("%F %T")}
    with open(out / "adapter_config.json", "w") as f:
        json.dump(cfg, f, indent=2)

    updates = max(1, a.iters // max(1, a.grad_accum))  # the schedule counts optimizer updates, iters counts micro-batches
    sched = build_schedule({"name": "cosine_decay", "warmup": a.warmup, "warmup_init": a.lr / 20,
                            "arguments": [a.lr, max(1, updates - a.warmup), a.lr / 10]})
    opt = optim.Adam(learning_rate=sched)
    args = TrainingArgs(batch_size=a.batch_size, iters=a.iters, val_batches=a.val_batches, steps_per_report=a.report_every,
                        steps_per_eval=a.eval_every, steps_per_save=a.save_every, adapter_file=str(out / "adapters.safetensors"),
                        max_seq_length=a.max_seq, grad_checkpoint=a.grad_checkpoint, grad_accumulation_steps=a.grad_accum)
    t1 = time.time()
    train(model, opt, train_set, valid_set, args=args, loss=masked_loss)
    print(f"TRAINING DONE in {(time.time() - t1) / 60:.1f} min; peak memory {mx.get_peak_memory() / 1e9:.2f} GB; adapters in {out}", flush=True)


if __name__ == "__main__":
    main()
